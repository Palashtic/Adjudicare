"""
Modular pricing service supporting multiple pricing methodologies.
Auto-selects methodology based on claim_type and place_of_service.
"""

import logging
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from src.models.claim import Claim, ClaimLine
from src.models.plan import Plan
from src.models.provider import Provider
from src.utils.codes import SAMPLE_CPT_CODES
from src.utils.constants import ClaimType, PlaceOfService
from src.utils.drg_weights import MS_DRG_TABLE, calculate_drg_payment, suggest_drg
from src.utils.rbrvs_rvu import (
    CONVERSION_FACTOR_2026,
    RBRVS_TABLE,
    calculate_medicare_allowed,
)

logger = logging.getLogger(__name__)


@dataclass
class LinePricingResult:
    """Result of pricing a single claim line."""

    line_number: int
    cpt_code: str
    charged: float
    allowed: float
    method: str
    rvu_details: dict[str, Any] | None = None


@dataclass
class PricingResult:
    """Result of pricing an entire claim."""

    method_used: str
    line_results: list[LinePricingResult]
    total_allowed: float
    total_charged: float
    discount_amount: float
    notes: list[str]


class Pricer:
    """
    Modular pricing service supporting RBRVS, DRG, PercentOfMedicare,
    FeeSchedule, and UCR methodologies.
    """

    def __init__(self, db: Session):
        self.db = db

    def price_claim(
        self,
        claim: Claim,
        provider: Provider | None = None,
        plan: Plan | None = None,
        force_method: str | None = None,
    ) -> PricingResult:
        """
        Price a claim using the appropriate methodology based on claim_type
        and place_of_service. Auto-selects: DRG for inpatient institutional,
        RBRVS for professional, FeeSchedule for contracted providers, etc.
        """
        method = force_method or self._select_methodology(claim, provider, plan)
        notes: list[str] = []

        if method == "DRG":
            return self._price_drg(claim, provider, plan, notes)
        elif method == "RBRVS":
            return self._price_rbrvs(claim, provider, notes)
        elif method == "PercentOfMedicare":
            return self._price_percent_of_medicare(claim, provider, plan, notes)
        elif method == "FeeSchedule":
            return self._price_fee_schedule(claim, provider, notes)
        elif method == "UCR":
            return self._price_ucr(claim, plan, notes)
        else:
            notes.append(f"Unknown method '{method}', falling back to FeeSchedule")
            return self._price_fee_schedule(claim, provider, notes)

    def _select_methodology(
        self,
        claim: Claim,
        provider: Provider | None,
        plan: Plan | None,
    ) -> str:
        """Auto-select pricing method based on claim_type and place_of_service."""
        claim_type = (claim.claim_type or "").lower()
        pos = claim.place_of_service or "11"

        # Inpatient institutional claims use DRG
        if claim_type == ClaimType.INSTITUTIONAL.value and pos == PlaceOfService.INPATIENT_HOSPITAL.value:
            # Check if we have a DRG (e.g., from primary diagnosis)
            drg = suggest_drg(
                claim.primary_icd10 or "",
                has_mcc=False,
                has_cc=False,
            )
            if drg and drg in MS_DRG_TABLE:
                logger.info("Selected DRG methodology for inpatient claim %s", claim.id)
                return "DRG"

        # Contracted in-network provider with fee schedule
        if provider and provider.network_status == "in_network" and provider.is_contracted(claim.service_date):
            logger.info("Selected FeeSchedule for contracted provider %s", provider.npi)
            return "FeeSchedule"

        # Reference-based plans (e.g., some HDHP) use PercentOfMedicare
        if plan and plan.plan_type and plan.plan_type.upper() == "HDHP":
            logger.info("Selected PercentOfMedicare for HDHP plan")
            return "PercentOfMedicare"

        # Out-of-network or no contract: UCR or RBRVS
        if provider and provider.network_status == "out_of_network":
            logger.info("Selected UCR for out-of-network claim")
            return "UCR"

        # Default: RBRVS (physician fee schedule) for professional claims
        logger.info("Selected RBRVS for professional claim %s", claim.id)
        return "RBRVS"

    def _price_drg(
        self,
        claim: Claim,
        _provider: Provider | None,
        _plan: Plan | None,
        notes: list[str],
    ) -> PricingResult:
        """Price inpatient claim using MS-DRG methodology."""
        drg_code = suggest_drg(
            claim.primary_icd10 or "",
            has_mcc=False,
            has_cc=False,
        )
        if not drg_code or drg_code not in MS_DRG_TABLE:
            notes.append("DRG not found for diagnosis; falling back to RBRVS")
            return self._price_rbrvs(claim, provider, notes)

        total_charged = claim.total_charge_amount or sum(
            line.charge_amount * line.quantity for line in claim.lines
        )
        drg_result = calculate_drg_payment(
            drg_code,
            total_charges=total_charged,
        )
        total_payment = drg_result["total_payment"]

        line_results: list[LinePricingResult] = []
        for line in claim.lines:
            charged = line.charge_amount * line.quantity
            # Allocate DRG payment proportionally by charge
            proportion = charged / total_charged if total_charged > 0 else 0
            line_allowed = round(total_payment * proportion, 2)
            line_results.append(
                LinePricingResult(
                    line_number=line.line_number,
                    cpt_code=line.cpt_code,
                    charged=charged,
                    allowed=line_allowed,
                    method="DRG",
                    rvu_details={"drg_code": drg_code, "drg_weight": drg_result.get("drg_weight")},
                )
            )

        discount = total_charged - total_payment
        notes.append(f"DRG {drg_code}: weight {drg_result.get('drg_weight')}, payment ${total_payment:.2f}")

        return PricingResult(
            method_used="DRG",
            line_results=line_results,
            total_allowed=round(total_payment, 2),
            total_charged=total_charged,
            discount_amount=round(discount, 2),
            notes=notes,
        )

    def _price_rbrvs(
        self,
        claim: Claim,
        _provider: Provider | None,
        notes: list[str],
    ) -> PricingResult:
        """Price using RBRVS (Medicare physician fee schedule)."""
        is_facility = self._is_facility_setting(claim.place_of_service or "11")
        line_results: list[LinePricingResult] = []
        total_allowed = 0.0
        total_charged = 0.0

        for line in claim.lines:
            charged = line.charge_amount * line.quantity
            total_charged += charged

            rvu_result = calculate_medicare_allowed(
                line.cpt_code,
                is_facility=is_facility,
                modifier=line.modifier,
            )
            if rvu_result:
                allowed = rvu_result["medicare_allowed"] * line.quantity
                line_results.append(
                    LinePricingResult(
                        line_number=line.line_number,
                        cpt_code=line.cpt_code,
                        charged=charged,
                        allowed=round(allowed, 2),
                        method="RBRVS",
                        rvu_details=rvu_result,
                    )
                )
                total_allowed += allowed
            else:
                # Fallback: use UCR-style or SAMPLE_CPT_CODES
                cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
                fallback = cpt_info.get("avg_cost", charged * 0.6) * line.quantity if cpt_info else charged * 0.6
                line_results.append(
                    LinePricingResult(
                        line_number=line.line_number,
                        cpt_code=line.cpt_code,
                        charged=charged,
                        allowed=round(fallback, 2),
                        method="RBRVS",
                        rvu_details=None,
                    )
                )
                total_allowed += fallback
                notes.append(f"CPT {line.cpt_code} not in RBRVS table; used fallback")

        return PricingResult(
            method_used="RBRVS",
            line_results=line_results,
            total_allowed=round(total_allowed, 2),
            total_charged=total_charged,
            discount_amount=round(total_charged - total_allowed, 2),
            notes=notes,
        )

    def _price_percent_of_medicare(
        self,
        claim: Claim,
        provider: Provider | None,
        plan: Plan | None,
        notes: list[str],
    ) -> PricingResult:
        """Price as percentage of Medicare allowed (reference-based)."""
        percent = 1.0
        if plan and hasattr(plan, "metal_tier") and plan.metal_tier:
            tier_mult = {"bronze": 0.85, "silver": 0.95, "gold": 1.0, "platinum": 1.05}
            percent = tier_mult.get(plan.metal_tier.lower(), 1.0)
        notes.append(f"PercentOfMedicare at {percent*100:.0f}%")

        is_facility = self._is_facility_setting(claim.place_of_service or "11")
        line_results: list[LinePricingResult] = []
        total_allowed = 0.0
        total_charged = 0.0

        for line in claim.lines:
            charged = line.charge_amount * line.quantity
            total_charged += charged

            rvu_result = calculate_medicare_allowed(
                line.cpt_code,
                is_facility=is_facility,
                modifier=line.modifier,
            )
            if rvu_result:
                medicare_allowed = rvu_result["medicare_allowed"] * line.quantity
                allowed = medicare_allowed * percent
                line_results.append(
                    LinePricingResult(
                        line_number=line.line_number,
                        cpt_code=line.cpt_code,
                        charged=charged,
                        allowed=round(allowed, 2),
                        method="PercentOfMedicare",
                        rvu_details=rvu_result,
                    )
                )
                total_allowed += allowed
            else:
                cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
                fallback = (
                    (cpt_info.get("avg_cost", charged * 0.6) * line.quantity * percent)
                    if cpt_info
                    else charged * 0.5
                )
                line_results.append(
                    LinePricingResult(
                        line_number=line.line_number,
                        cpt_code=line.cpt_code,
                        charged=charged,
                        allowed=round(fallback, 2),
                        method="PercentOfMedicare",
                        rvu_details=None,
                    )
                )
                total_allowed += fallback

        return PricingResult(
            method_used="PercentOfMedicare",
            line_results=line_results,
            total_allowed=round(total_allowed, 2),
            total_charged=total_charged,
            discount_amount=round(total_charged - total_allowed, 2),
            notes=notes,
        )

    def _price_fee_schedule(
        self,
        claim: Claim,
        provider: Provider | None,
        notes: list[str],
    ) -> PricingResult:
        """Price using contracted fee schedule (min of charged and fee schedule) * modifier."""
        rate_modifier = provider.contracted_rate_modifier if provider else 1.0
        notes.append(f"FeeSchedule with rate modifier {rate_modifier}")

        line_results: list[LinePricingResult] = []
        total_allowed = 0.0
        total_charged = 0.0

        for line in claim.lines:
            charged = line.charge_amount * line.quantity
            total_charged += charged

            cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
            fee_schedule = cpt_info.get("avg_cost", charged * 0.8) if cpt_info else charged * 0.8
            line_allowed = min(line.charge_amount, fee_schedule) * line.quantity * rate_modifier
            total_allowed += line_allowed

            line_results.append(
                LinePricingResult(
                    line_number=line.line_number,
                    cpt_code=line.cpt_code,
                    charged=charged,
                    allowed=round(line_allowed, 2),
                    method="FeeSchedule",
                    rvu_details={"rate_modifier": rate_modifier, "fee_schedule": fee_schedule},
                )
            )

        return PricingResult(
            method_used="FeeSchedule",
            line_results=line_results,
            total_allowed=round(total_allowed, 2),
            total_charged=total_charged,
            discount_amount=round(total_charged - total_allowed, 2),
            notes=notes,
        )

    def _price_ucr(
        self,
        claim: Claim,
        _plan: Plan | None,
        notes: list[str],
    ) -> PricingResult:
        """Price using Usual, Customary, Reasonable - typically percentile of market rates."""
        # UCR: use 80th percentile of reference (here: avg_cost from codes) or charged, whichever is lower
        notes.append("UCR: 80th percentile of reference data")

        line_results: list[LinePricingResult] = []
        total_allowed = 0.0
        total_charged = 0.0

        for line in claim.lines:
            charged = line.charge_amount * line.quantity
            total_charged += charged

            cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
            ucr_reference = cpt_info.get("avg_cost", charged * 0.7) * 1.2 if cpt_info else charged * 0.85
            line_allowed = min(charged, ucr_reference) * line.quantity
            total_allowed += line_allowed

            line_results.append(
                LinePricingResult(
                    line_number=line.line_number,
                    cpt_code=line.cpt_code,
                    charged=charged,
                    allowed=round(line_allowed, 2),
                    method="UCR",
                    rvu_details={"ucr_reference": ucr_reference},
                )
            )

        return PricingResult(
            method_used="UCR",
            line_results=line_results,
            total_allowed=round(total_allowed, 2),
            total_charged=total_charged,
            discount_amount=round(total_charged - total_allowed, 2),
            notes=notes,
        )

    def _is_facility_setting(self, pos: str) -> bool:
        facility_codes = {
            PlaceOfService.INPATIENT_HOSPITAL.value,
            PlaceOfService.OUTPATIENT_HOSPITAL.value,
            PlaceOfService.EMERGENCY_ROOM.value,
            PlaceOfService.AMBULATORY_SURGICAL.value,
        }
        return pos in facility_codes
