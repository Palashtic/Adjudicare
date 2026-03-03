from datetime import date, datetime
from sqlalchemy import String, Float, Date, DateTime, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.db.database import Base


class Appeal(Base):
    __tablename__ = "appeals"

    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    claim_id: Mapped[str] = mapped_column(String(30), ForeignKey("claims.id"))
    member_id: Mapped[str] = mapped_column(String(20), ForeignKey("members.id"))

    appeal_level: Mapped[int] = mapped_column(Integer, default=1)  # 1=first, 2=second, 3=external/IRO
    appeal_type: Mapped[str] = mapped_column(String(30), default="standard")  # standard, expedited, external
    status: Mapped[str] = mapped_column(String(30), default="submitted")
    # submitted, under_review, additional_info_requested, resolved_upheld, resolved_overturned, withdrawn, escalated

    filed_by: Mapped[str] = mapped_column(String(20))  # member, provider, authorized_representative
    filed_by_name: Mapped[str] = mapped_column(String(200))
    contact_phone: Mapped[str | None] = mapped_column(String(15), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(200), nullable=True)

    original_denial_reason: Mapped[str] = mapped_column(Text)
    original_denial_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    original_denied_amount: Mapped[float] = mapped_column(Float, default=0.0)

    appeal_reason: Mapped[str] = mapped_column(Text)
    supporting_documentation: Mapped[str | None] = mapped_column(Text, nullable=True)
    clinical_rationale: Mapped[str | None] = mapped_column(Text, nullable=True)
    additional_icd10_codes: Mapped[str | None] = mapped_column(String(100), nullable=True)

    assigned_reviewer_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    reviewer_specialty: Mapped[str | None] = mapped_column(String(100), nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    resolution: Mapped[str | None] = mapped_column(String(30), nullable=True)  # upheld, overturned, partial
    resolution_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    overturned_amount: Mapped[float] = mapped_column(Float, default=0.0)

    sla_deadline: Mapped[date] = mapped_column(Date)
    filed_date: Mapped[date] = mapped_column(Date, default=date.today)
    acknowledged_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    resolved_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    priority: Mapped[int] = mapped_column(Integer, default=5)  # 1=highest, 10=lowest
    is_expedited: Mapped[bool] = mapped_column(default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    @property
    def is_overdue(self) -> bool:
        if self.status in ("resolved_upheld", "resolved_overturned", "withdrawn"):
            return False
        return date.today() > self.sla_deadline

    @property
    def days_remaining(self) -> int:
        return (self.sla_deadline - date.today()).days

    @property
    def turnaround_days(self) -> int | None:
        if self.resolved_date:
            return (self.resolved_date - self.filed_date).days
        return None


class Grievance(Base):
    __tablename__ = "grievances"

    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    member_id: Mapped[str] = mapped_column(String(20), ForeignKey("members.id"))
    category: Mapped[str] = mapped_column(String(50))
    # quality_of_care, access, billing, customer_service, network, benefits, other
    subcategory: Mapped[str | None] = mapped_column(String(50), nullable=True)

    description: Mapped[str] = mapped_column(Text)
    desired_resolution: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(30), default="open")
    priority: Mapped[int] = mapped_column(Integer, default=5)
    assigned_to: Mapped[str | None] = mapped_column(String(20), nullable=True)
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)

    filed_date: Mapped[date] = mapped_column(Date, default=date.today)
    resolved_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    sla_deadline: Mapped[date] = mapped_column(Date)

    related_claim_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    related_provider_npi: Mapped[str | None] = mapped_column(String(10), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
