"""
Appeals workflow management for claims adjudication engine.
Handles filing, review, resolution, escalation, grievances, and analytics.
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import case, func
from sqlalchemy.orm import Session

from src.models.appeal import Appeal, Grievance
from src.models.claim import Claim
from src.models.member import Member
from src.services.claims_processor import ClaimsProcessor
from src.utils.constants import ClaimStatus

logger = logging.getLogger(__name__)

STANDARD_SLA_DAYS = 30
EXPEDITED_SLA_HOURS = 72


@dataclass
class AppealStats:
    """Analytics dataclass for appeal metrics."""

    total_appeals: int
    open: int
    resolved: int
    overturn_rate: float
    avg_turnaround_days: float
    overdue_count: int
    by_denial_reason: dict[str, dict]  # denial_reason -> {total, overturned, overturn_rate}


class AppealService:
    """Manages appeals workflow, SLA tracking, and analytics."""

    def __init__(self, db: Session):
        self.db = db

    def file_appeal(
        self,
        claim_id: str,
        member_id: str,
        appeal_reason: str,
        filed_by: str = "member",
        filed_by_name: str = "",
        appeal_type: str = "standard",
        contact_phone: str | None = None,
        contact_email: str | None = None,
        supporting_documentation: str | None = None,
        clinical_rationale: str | None = None,
        additional_icd10_codes: str | None = None,
    ) -> Appeal:
        """
        Create a new appeal for a denied claim.
        Sets SLA deadline: 30 days standard, 72 hours expedited.
        """
        claim = self.db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            raise ValueError(f"Claim {claim_id} not found")
        if claim.status != ClaimStatus.DENIED.value:
            raise ValueError(f"Claim {claim_id} is not denied (status: {claim.status})")

        member = self.db.query(Member).filter(Member.id == member_id).first()
        if not member:
            raise ValueError(f"Member {member_id} not found")

        appeal_id = f"APL-{uuid.uuid4().hex[:12].upper()}"
        filed_date = date.today()
        is_expedited = appeal_type == "expedited"

        if is_expedited:
            sla_deadline = filed_date + timedelta(hours=EXPEDITED_SLA_HOURS)
        else:
            sla_deadline = filed_date + timedelta(days=STANDARD_SLA_DAYS)

        appeal = Appeal(
            id=appeal_id,
            claim_id=claim_id,
            member_id=member_id,
            appeal_level=1,
            appeal_type=appeal_type,
            status="submitted",
            filed_by=filed_by,
            filed_by_name=filed_by_name,
            contact_phone=contact_phone,
            contact_email=contact_email,
            original_denial_reason=claim.denial_reason or "Unknown",
            original_denial_code=claim.denial_code,
            original_denied_amount=claim.total_charge_amount,
            appeal_reason=appeal_reason,
            supporting_documentation=supporting_documentation,
            clinical_rationale=clinical_rationale,
            additional_icd10_codes=additional_icd10_codes,
            sla_deadline=sla_deadline,
            filed_date=filed_date,
            is_expedited=is_expedited,
            priority=3 if is_expedited else 5,
        )
        self.db.add(appeal)
        self.db.commit()
        self.db.refresh(appeal)
        logger.info(
            "Appeal %s filed for claim %s (SLA: %s)",
            appeal_id,
            claim_id,
            sla_deadline,
        )
        return appeal

    def review_appeal(
        self,
        appeal_id: str,
        reviewer_id: str,
        review_notes: str | None = None,
    ) -> Appeal:
        """Assign appeal for review and acknowledge receipt."""
        appeal = self.db.query(Appeal).filter(Appeal.id == appeal_id).first()
        if not appeal:
            raise ValueError(f"Appeal {appeal_id} not found")
        if appeal.status not in ("submitted", "additional_info_requested"):
            raise ValueError(f"Appeal {appeal_id} cannot be reviewed (status: {appeal.status})")

        appeal.status = "under_review"
        appeal.assigned_reviewer_id = reviewer_id
        appeal.acknowledged_date = date.today()
        appeal.review_notes = review_notes
        self.db.commit()
        self.db.refresh(appeal)
        logger.info("Appeal %s assigned to reviewer %s", appeal_id, reviewer_id)
        return appeal

    def resolve_appeal(
        self,
        appeal_id: str,
        resolution: str,
        resolution_reason: str | None = None,
        overturned_amount: float = 0.0,
    ) -> Appeal:
        """
        Resolve appeal as upheld, overturned, or partial.
        When overturned: reverse claim denial, re-adjudicate, update claim status.
        """
        if resolution not in ("upheld", "overturned", "partial"):
            raise ValueError(f"Invalid resolution: {resolution}")

        appeal = self.db.query(Appeal).filter(Appeal.id == appeal_id).first()
        if not appeal:
            raise ValueError(f"Appeal {appeal_id} not found")
        if appeal.status not in ("under_review", "additional_info_requested"):
            raise ValueError(f"Appeal {appeal_id} cannot be resolved (status: {appeal.status})")

        resolved_date = date.today()
        status_map = {
            "upheld": "resolved_upheld",
            "overturned": "resolved_overturned",
            "partial": "resolved_partial",
        }
        appeal.status = status_map[resolution]
        appeal.resolution = resolution
        appeal.resolution_reason = resolution_reason
        appeal.overturned_amount = overturned_amount
        appeal.resolved_date = resolved_date

        if resolution == "overturned":
            self._process_overturn(appeal)
        elif resolution == "partial":
            self._process_partial_overturn(appeal)

        self.db.commit()
        self.db.refresh(appeal)
        logger.info(
            "Appeal %s resolved as %s (claim %s)",
            appeal_id,
            resolution,
            appeal.claim_id,
        )
        return appeal

    def _process_overturn(self, appeal: Appeal) -> None:
        """Reverse claim denial and re-adjudicate."""
        claim = self.db.query(Claim).filter(Claim.id == appeal.claim_id).first()
        if not claim:
            logger.error("Claim %s not found for appeal overturn", appeal.claim_id)
            return

        claim.denial_reason = None
        claim.denial_code = None
        claim.status = ClaimStatus.ELIGIBLE.value

        processor = ClaimsProcessor(self.db)
        processor.process_claim(claim)
        logger.info("Claim %s re-adjudicated after appeal overturn", claim.id)

    def _process_partial_overturn(self, appeal: Appeal) -> None:
        """Apply partial overturn: update claim with overturned amount."""
        claim = self.db.query(Claim).filter(Claim.id == appeal.claim_id).first()
        if not claim or appeal.overturned_amount <= 0:
            return

        claim.denial_reason = None
        claim.denial_code = None
        claim.status = ClaimStatus.APPROVED.value
        claim.allowed_amount = appeal.overturned_amount
        claim.paid_amount = appeal.overturned_amount
        claim.adjudication_date = date.today()
        claim.updated_at = datetime.now(timezone.utc)

        total_charge = sum(line.charge_amount * line.quantity for line in claim.lines)
        for line in claim.lines:
            line.adjudication_status = "approved"
            line.denial_reason = None
            line.allowed_amount = line.charge_amount * line.quantity
            line.paid_amount = (
                round(
                    appeal.overturned_amount
                    * (line.charge_amount * line.quantity / total_charge)
                    if total_charge
                    else 0,
                    2,
                )
            )

        logger.info(
            "Claim %s partially approved (amount: %s) after appeal",
            claim.id,
            appeal.overturned_amount,
        )

    def escalate_appeal(self, appeal_id: str) -> Appeal:
        """Escalate appeal to next level (e.g., level 2 or external IRO)."""
        appeal = self.db.query(Appeal).filter(Appeal.id == appeal_id).first()
        if not appeal:
            raise ValueError(f"Appeal {appeal_id} not found")
        if appeal.status not in ("under_review", "additional_info_requested"):
            raise ValueError(f"Appeal {appeal_id} cannot be escalated (status: {appeal.status})")

        new_level = min(appeal.appeal_level + 1, 3)
        appeal.appeal_level = new_level
        appeal.status = "submitted"
        appeal.appeal_type = "external" if new_level == 3 else appeal.appeal_type
        appeal.assigned_reviewer_id = None
        appeal.review_notes = None

        if new_level == 3:
            appeal.sla_deadline = date.today() + timedelta(days=45)

        self.db.commit()
        self.db.refresh(appeal)
        logger.info("Appeal %s escalated to level %s", appeal_id, new_level)
        return appeal

    def file_grievance(
        self,
        member_id: str,
        category: str,
        description: str,
        subcategory: str | None = None,
        desired_resolution: str | None = None,
        related_claim_id: str | None = None,
        related_provider_npi: str | None = None,
    ) -> Grievance:
        """File a non-claim grievance (quality of care, access, etc.)."""
        member = self.db.query(Member).filter(Member.id == member_id).first()
        if not member:
            raise ValueError(f"Member {member_id} not found")

        grievance_id = f"GRV-{uuid.uuid4().hex[:12].upper()}"
        filed_date = date.today()
        sla_deadline = filed_date + timedelta(days=30)

        grievance = Grievance(
            id=grievance_id,
            member_id=member_id,
            category=category,
            subcategory=subcategory,
            description=description,
            desired_resolution=desired_resolution,
            status="open",
            filed_date=filed_date,
            sla_deadline=sla_deadline,
            related_claim_id=related_claim_id,
            related_provider_npi=related_provider_npi,
        )
        self.db.add(grievance)
        self.db.commit()
        self.db.refresh(grievance)
        logger.info("Grievance %s filed for member %s", grievance_id, member_id)
        return grievance

    def get_appeal_stats(self) -> AppealStats:
        """
        Calculate appeal statistics including overturn rates by denial reason,
        average turnaround, and overdue count.
        """
        total = self.db.query(Appeal).count()
        open_statuses = ("submitted", "under_review", "additional_info_requested")
        open_count = (
            self.db.query(Appeal)
            .filter(Appeal.status.in_(open_statuses))
            .count()
        )
        resolved_count = (
            self.db.query(Appeal)
            .filter(
                Appeal.status.in_(
                    ("resolved_upheld", "resolved_overturned", "resolved_partial")
                )
            )
            .count()
        )

        overturned_count = (
            self.db.query(Appeal)
            .filter(Appeal.status == "resolved_overturned")
            .count()
        )
        partial_count = (
            self.db.query(Appeal)
            .filter(Appeal.status == "resolved_partial")
            .count()
        )
        overturn_rate = (
            (overturned_count + partial_count) / resolved_count
            if resolved_count > 0
            else 0.0
        )

        avg_turnaround = (
            self.db.query(func.avg(func.julianday(Appeal.resolved_date) - func.julianday(Appeal.filed_date)))
            .filter(Appeal.resolved_date.isnot(None))
            .scalar()
        )
        avg_turnaround_days = float(avg_turnaround) if avg_turnaround else 0.0

        overdue_count = 0
        for appeal in self.db.query(Appeal).filter(Appeal.status.in_(open_statuses)):
            if appeal.is_overdue:
                overdue_count += 1

        by_denial_reason: dict[str, dict] = {}
        for row in (
            self.db.query(
                Appeal.original_denial_reason,
                func.count(Appeal.id).label("total"),
                func.sum(
                    case(
                        (Appeal.status.in_(("resolved_overturned", "resolved_partial")), 1),
                        else_=0,
                    )
                ).label("overturned"),
            )
            .filter(Appeal.resolved_date.isnot(None))
            .group_by(Appeal.original_denial_reason)
        ):
            reason = row.original_denial_reason or "unknown"
            total_r = row.total or 0
            overturn_r = int(row.overturned or 0)
            by_denial_reason[reason] = {
                "total": total_r,
                "overturned": overturn_r,
                "overturn_rate": overturn_r / total_r if total_r else 0.0,
            }

        return AppealStats(
            total_appeals=total,
            open=open_count,
            resolved=resolved_count,
            overturn_rate=overturn_rate,
            avg_turnaround_days=avg_turnaround_days,
            overdue_count=overdue_count,
            by_denial_reason=by_denial_reason,
        )
