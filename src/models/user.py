from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, Integer, Text, Float
from sqlalchemy.orm import Mapped, mapped_column

from src.db.database import Base


class User(Base):
    """System users: adjusters, supervisors, analysts, admins."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(200), unique=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(200))

    role: Mapped[str] = mapped_column(String(30), default="adjuster")
    # admin, supervisor, adjuster, analyst, auditor, member_services, provider_relations, readonly
    department: Mapped[str | None] = mapped_column(String(50), nullable=True)
    supervisor_id: Mapped[str | None] = mapped_column(String(30), nullable=True)

    specialties: Mapped[str | None] = mapped_column(Text, nullable=True)  # comma-separated
    max_claim_authority: Mapped[float] = mapped_column(Float, default=10000.0)
    can_view_phi: Mapped[bool] = mapped_column(Boolean, default=True)
    can_approve_appeals: Mapped[bool] = mapped_column(Boolean, default=False)
    can_modify_rules: Mapped[bool] = mapped_column(Boolean, default=False)
    can_export_data: Mapped[bool] = mapped_column(Boolean, default=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_online: Mapped[bool] = mapped_column(Boolean, default=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True)

    current_queue_depth: Mapped[int] = mapped_column(Integer, default=0)
    max_queue_depth: Mapped[int] = mapped_column(Integer, default=50)

    claims_processed_today: Mapped[int] = mapped_column(Integer, default=0)
    total_claims_processed: Mapped[int] = mapped_column(Integer, default=0)
    accuracy_rate: Mapped[float] = mapped_column(Float, default=1.0)
    avg_handle_time_seconds: Mapped[float] = mapped_column(Float, default=0.0)

    last_login: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    @property
    def has_capacity(self) -> bool:
        return self.is_available and self.current_queue_depth < self.max_queue_depth


class WorkQueueItem(Base):
    """Items pending human review, assigned to adjusters."""

    __tablename__ = "work_queue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_id: Mapped[str] = mapped_column(String(30), index=True)
    assigned_to: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)

    queue_type: Mapped[str] = mapped_column(String(30))
    # pend_review, fraud_review, appeal, auth_review, qa_sample, escalation
    pend_reason: Mapped[str] = mapped_column(String(100))
    priority: Mapped[int] = mapped_column(Integer, default=5, index=True)
    complexity_score: Mapped[float] = mapped_column(Float, default=1.0)

    claim_amount: Mapped[float] = mapped_column(Float, default=0.0)
    member_id: Mapped[str] = mapped_column(String(20))
    provider_npi: Mapped[str] = mapped_column(String(10))

    sla_deadline: Mapped[datetime] = mapped_column(DateTime, index=True)
    sla_hours: Mapped[int] = mapped_column(Integer, default=24)

    status: Mapped[str] = mapped_column(String(20), default="queued")
    # queued, assigned, in_progress, completed, escalated, reassigned

    assigned_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    resolution: Mapped[str | None] = mapped_column(String(30), nullable=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    escalated_from: Mapped[str | None] = mapped_column(String(30), nullable=True)
    escalation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    @property
    def is_overdue(self) -> bool:
        return datetime.utcnow() > self.sla_deadline and self.status not in ("completed",)

    @property
    def wait_time_minutes(self) -> float:
        if self.assigned_at:
            return (self.assigned_at - self.created_at).total_seconds() / 60
        return (datetime.utcnow() - self.created_at).total_seconds() / 60
