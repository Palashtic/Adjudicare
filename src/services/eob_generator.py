"""
Generates Explanation of Benefits (EOB) documents after claim adjudication.
"""

import json
import logging
import uuid
from datetime import date

from sqlalchemy.orm import Session

from src.models.claim import Claim
from src.models.member import Member, MemberAccumulator
from src.models.plan import Plan
from src.models.provider import Provider
from src.models.eob import ExplanationOfBenefits
from src.utils.codes import SAMPLE_CPT_CODES
from src.services.benefit_calculator import CostShareBreakdown

logger = logging.getLogger(__name__)


class EOBGenerator:
    def __init__(self, db: Session):
        self.db = db

    def generate(
        self,
        claim: Claim,
        member: Member,
        plan: Plan,
        provider: Provider | None,
        cost_share: CostShareBreakdown,
    ) -> ExplanationOfBenefits:
        eob_id = f"EOB-{uuid.uuid4().hex[:12].upper()}"

        provider_name = "Unknown Provider"
        if provider:
            if provider.organization_name:
                provider_name = provider.organization_name
            else:
                provider_name = f"{provider.first_name or ''} {provider.last_name or ''}".strip()

        # build line details
        line_details = []
        for line in claim.lines:
            cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code, {})
            description = cpt_info.get("description", f"Procedure {line.cpt_code}")
            line_details.append({
                "line_number": line.line_number,
                "cpt_code": line.cpt_code,
                "description": description,
                "quantity": line.quantity,
                "charge_amount": line.charge_amount,
                "allowed_amount": line.allowed_amount,
                "plan_paid": line.paid_amount,
                "status": line.adjudication_status,
            })

        # get current accumulator state
        plan_year = claim.service_date.year
        network_tier = claim.network_status

        ded_acc = (
            self.db.query(MemberAccumulator)
            .filter(
                MemberAccumulator.member_id == member.id,
                MemberAccumulator.plan_year == plan_year,
                MemberAccumulator.accumulator_type == "deductible",
                MemberAccumulator.network_tier == network_tier,
            )
            .first()
        )
        oop_acc = (
            self.db.query(MemberAccumulator)
            .filter(
                MemberAccumulator.member_id == member.id,
                MemberAccumulator.plan_year == plan_year,
                MemberAccumulator.accumulator_type == "out_of_pocket_max",
                MemberAccumulator.network_tier == network_tier,
            )
            .first()
        )

        plan_discount = round(claim.total_charge_amount - cost_share.allowed_amount, 2)

        message = self._generate_message(claim, cost_share)

        eob = ExplanationOfBenefits(
            id=eob_id,
            claim_id=claim.id,
            member_id=member.id,
            member_name=f"{member.first_name} {member.last_name}",
            plan_name=plan.name,
            plan_id=plan.id,
            provider_name=provider_name,
            provider_npi=claim.provider_npi,
            service_date=claim.service_date,
            total_charges=claim.total_charge_amount,
            plan_discount=plan_discount,
            allowed_amount=cost_share.allowed_amount,
            applied_to_deductible=cost_share.deductible_applied,
            copay=cost_share.copay,
            coinsurance=cost_share.coinsurance,
            member_responsibility=cost_share.member_responsibility,
            plan_paid=cost_share.plan_paid,
            deductible_ytd=ded_acc.accumulated_amount if ded_acc else 0.0,
            deductible_remaining=ded_acc.remaining if ded_acc else 0.0,
            oop_ytd=oop_acc.accumulated_amount if oop_acc else 0.0,
            oop_remaining=oop_acc.remaining if oop_acc else 0.0,
            status=claim.status,
            denial_reason=claim.denial_reason,
            message=message,
            line_details=json.dumps(line_details),
            generated_date=date.today(),
        )

        self.db.add(eob)

        claim.eob_id = eob_id
        self.db.flush()

        logger.info("Generated EOB %s for claim %s", eob_id, claim.id)
        return eob

    def _generate_message(self, claim: Claim, cost_share: CostShareBreakdown) -> str:
        parts = []

        if claim.status == "approved":
            parts.append(
                "This claim has been processed and approved. "
                "The amounts shown below reflect your plan's benefit design."
            )
        elif claim.status == "denied":
            parts.append(
                f"This claim has been denied. Reason: {claim.denial_reason}. "
                "If you believe this denial is in error, you may file an appeal "
                "within 180 days of this notice."
            )
        elif claim.status == "pending_review":
            parts.append(
                "This claim is pending additional review. "
                "You will receive an updated EOB once the review is complete."
            )

        for note in cost_share.notes:
            parts.append(note)

        if cost_share.member_responsibility > 0:
            parts.append(
                f"Your total responsibility for this claim is ${cost_share.member_responsibility:.2f}. "
                "Your provider may bill you for this amount."
            )

        return " | ".join(parts)
