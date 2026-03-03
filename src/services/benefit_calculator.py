"""
Calculates member cost sharing (deductible, copay, coinsurance, OOP max)
based on plan design and current accumulator state.
"""

import logging

from sqlalchemy.orm import Session

from src.models.claim import Claim, ClaimLine
from src.models.member import Member
from src.models.plan import Plan, PlanBenefit
from src.models.provider import Provider
from src.services.eligibility_service import EligibilityService
from src.utils.codes import SAMPLE_CPT_CODES, is_preventive_service
from src.utils.constants import NetworkStatus, PlaceOfService

logger = logging.getLogger(__name__)


class CostShareBreakdown:
    def __init__(self):
        self.allowed_amount: float = 0.0
        self.deductible_applied: float = 0.0
        self.copay: float = 0.0
        self.coinsurance: float = 0.0
        self.plan_paid: float = 0.0
        self.member_responsibility: float = 0.0
        self.is_preventive: bool = False
        self.notes: list[str] = []


class BenefitCalculator:
    def __init__(self, db: Session):
        self.db = db
        self.eligibility_service = EligibilityService(db)

    def calculate(
        self, claim: Claim, member: Member, plan: Plan, provider: Provider | None
    ) -> CostShareBreakdown:
        result = CostShareBreakdown()

        icd_codes = [c for c in [claim.primary_icd10, claim.secondary_icd10, claim.tertiary_icd10] if c]
        cpt_codes = [line.cpt_code for line in claim.lines]
        result.is_preventive = any(
            is_preventive_service(cpt, icd_codes) for cpt in cpt_codes
        )

        # determine allowed amount using contracted rates
        result.allowed_amount = self._calculate_allowed_amount(claim, provider)

        if result.is_preventive and plan.preventive_covered_100:
            result.plan_paid = result.allowed_amount
            result.member_responsibility = 0.0
            result.notes.append("Preventive service covered at 100%")
            return result

        network_tier = provider.network_status if provider else NetworkStatus.OUT_OF_NETWORK.value
        is_in_network = network_tier in (NetworkStatus.IN_NETWORK.value, NetworkStatus.TIER1.value, NetworkStatus.TIER2.value)

        plan_year = claim.service_date.year
        deductible_limit = (
            plan.in_network_deductible_individual if is_in_network
            else plan.oon_deductible_individual
        )
        oop_limit = (
            plan.in_network_oop_max_individual if is_in_network
            else plan.oon_oop_max_individual
        )
        coinsurance_rate = (
            plan.in_network_coinsurance if is_in_network
            else plan.oon_coinsurance
        )

        # fetch/create accumulators
        ded_acc = self.eligibility_service.get_or_create_accumulator(
            member.id, plan_year, "deductible", network_tier, deductible_limit
        )
        oop_acc = self.eligibility_service.get_or_create_accumulator(
            member.id, plan_year, "out_of_pocket_max", network_tier, oop_limit
        )

        # if OOP max already met, plan pays everything
        if oop_acc.is_met:
            result.plan_paid = result.allowed_amount
            result.member_responsibility = 0.0
            result.notes.append("Out-of-pocket maximum already met; plan pays 100%")
            return result

        remaining_after_allowed = result.allowed_amount

        # step 1: copay
        copay = self._determine_copay(claim, plan, is_in_network)
        copay = min(copay, remaining_after_allowed)
        result.copay = copay
        remaining_after_allowed -= copay

        # step 2: deductible
        if not ded_acc.is_met and remaining_after_allowed > 0:
            deductible_to_apply = min(ded_acc.remaining, remaining_after_allowed)
            result.deductible_applied = deductible_to_apply
            self.eligibility_service.update_accumulator(ded_acc, deductible_to_apply)
            remaining_after_allowed -= deductible_to_apply
            result.notes.append(f"Applied ${deductible_to_apply:.2f} to deductible")
        elif ded_acc.is_met:
            result.notes.append("Deductible already met")

        # step 3: coinsurance on remainder
        if remaining_after_allowed > 0:
            member_coinsurance = round(remaining_after_allowed * coinsurance_rate, 2)
            result.coinsurance = member_coinsurance
            result.notes.append(f"Coinsurance: member pays {coinsurance_rate*100:.0f}%")

        # step 4: check OOP cap on total member cost
        total_member_cost = result.copay + result.deductible_applied + result.coinsurance
        oop_remaining = oop_acc.remaining
        if total_member_cost > oop_remaining:
            excess = total_member_cost - oop_remaining
            result.coinsurance = max(0, result.coinsurance - excess)
            total_member_cost = oop_remaining
            result.notes.append("Out-of-pocket maximum reached; remaining covered by plan")

        self.eligibility_service.update_accumulator(oop_acc, total_member_cost)

        result.member_responsibility = round(total_member_cost, 2)
        result.plan_paid = round(result.allowed_amount - result.member_responsibility, 2)

        return result

    def _calculate_allowed_amount(self, claim: Claim, provider: Provider | None) -> float:
        """
        Allowed amount = min(charged, fee schedule) * contracted rate modifier.
        Uses CPT reference data as a proxy for a full fee schedule.
        """
        rate_modifier = provider.contracted_rate_modifier if provider else 0.60
        total = 0.0
        for line in claim.lines:
            cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
            if cpt_info:
                fee_schedule = cpt_info["avg_cost"]
                line_allowed = min(line.charge_amount, fee_schedule) * line.quantity * rate_modifier
            else:
                line_allowed = line.charge_amount * line.quantity * rate_modifier * 0.80
            line.allowed_amount = round(line_allowed, 2)
            total += line.allowed_amount
        return round(total, 2)

    def _determine_copay(self, claim: Claim, plan: Plan, is_in_network: bool) -> float:
        if not is_in_network:
            return 0.0  # OON typically uses deductible+coinsurance only

        pos = claim.place_of_service
        if pos == PlaceOfService.EMERGENCY_ROOM.value:
            return plan.in_network_copay_er
        elif pos == PlaceOfService.URGENT_CARE.value:
            return plan.in_network_copay_urgent_care

        # check if any line is a specialist visit
        for line in claim.lines:
            cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
            if cpt_info and cpt_info["category"] in ("Surgery", "Radiology"):
                return plan.in_network_copay_specialist

        # check plan benefit overrides
        for line in claim.lines:
            cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
            if cpt_info:
                benefit = (
                    self.db.query(PlanBenefit)
                    .filter(
                        PlanBenefit.plan_id == plan.id,
                        PlanBenefit.service_category == cpt_info["category"],
                    )
                    .first()
                )
                if benefit and benefit.copay_override is not None:
                    return benefit.copay_override

        return plan.in_network_copay_pcp
