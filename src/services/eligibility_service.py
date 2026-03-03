from datetime import date
import logging

from sqlalchemy.orm import Session

from src.models.member import Member, MemberAccumulator
from src.models.plan import Plan
from src.schemas.member import MemberEligibilityResponse

logger = logging.getLogger(__name__)


class EligibilityService:
    def __init__(self, db: Session):
        self.db = db

    def check_eligibility(self, member_id: str, service_date: date) -> MemberEligibilityResponse:
        member = self.db.query(Member).filter(Member.id == member_id).first()
        if not member:
            return MemberEligibilityResponse(
                member_id=member_id,
                is_eligible=False,
                plan_id="",
                plan_name="",
                effective_date=date.today(),
                termination_date=None,
                reason="Member not found",
            )

        plan = self.db.query(Plan).filter(Plan.id == member.plan_id).first()
        if not plan:
            return MemberEligibilityResponse(
                member_id=member_id,
                is_eligible=False,
                plan_id=member.plan_id,
                plan_name="Unknown",
                effective_date=member.effective_date,
                termination_date=member.termination_date,
                reason="Plan not found",
            )

        if not member.is_active:
            reason = "Member coverage is not active"
        elif service_date < member.effective_date:
            reason = f"Service date {service_date} is before coverage effective date {member.effective_date}"
        elif member.termination_date and service_date > member.termination_date:
            reason = f"Service date {service_date} is after coverage termination date {member.termination_date}"
        elif not plan.is_active:
            reason = "Plan is no longer active"
        else:
            reason = None

        is_eligible = reason is None
        logger.info(
            "Eligibility check for member %s on %s: %s",
            member_id,
            service_date,
            "eligible" if is_eligible else reason,
        )

        return MemberEligibilityResponse(
            member_id=member_id,
            is_eligible=is_eligible,
            plan_id=plan.id,
            plan_name=plan.name,
            effective_date=member.effective_date,
            termination_date=member.termination_date,
            reason=reason,
        )

    def get_accumulators(
        self, member_id: str, plan_year: int, network_tier: str = "in_network"
    ) -> list[MemberAccumulator]:
        return (
            self.db.query(MemberAccumulator)
            .filter(
                MemberAccumulator.member_id == member_id,
                MemberAccumulator.plan_year == plan_year,
                MemberAccumulator.network_tier == network_tier,
            )
            .all()
        )

    def get_or_create_accumulator(
        self,
        member_id: str,
        plan_year: int,
        accumulator_type: str,
        network_tier: str,
        limit_amount: float,
    ) -> MemberAccumulator:
        acc = (
            self.db.query(MemberAccumulator)
            .filter(
                MemberAccumulator.member_id == member_id,
                MemberAccumulator.plan_year == plan_year,
                MemberAccumulator.accumulator_type == accumulator_type,
                MemberAccumulator.network_tier == network_tier,
            )
            .first()
        )
        if not acc:
            acc = MemberAccumulator(
                member_id=member_id,
                plan_year=plan_year,
                accumulator_type=accumulator_type,
                network_tier=network_tier,
                accumulated_amount=0.0,
                limit_amount=limit_amount,
            )
            self.db.add(acc)
            self.db.flush()
        return acc

    def update_accumulator(
        self, accumulator: MemberAccumulator, amount: float
    ) -> MemberAccumulator:
        accumulator.accumulated_amount = min(
            accumulator.accumulated_amount + amount,
            accumulator.limit_amount,
        )
        self.db.flush()
        return accumulator
