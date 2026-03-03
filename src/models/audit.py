from datetime import datetime
from sqlalchemy import String, DateTime, Text, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from src.db.database import Base


class AuditLog(Base):
    """HIPAA-compliant immutable audit trail for all PHI access and system actions."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    event_type: Mapped[str] = mapped_column(String(50), index=True)
    # phi_access, claim_action, config_change, login, logout, export, search, rule_change

    actor_id: Mapped[str] = mapped_column(String(50), index=True)
    actor_role: Mapped[str] = mapped_column(String(30))
    actor_ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    actor_user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)

    action: Mapped[str] = mapped_column(String(50))
    # view, create, update, delete, approve, deny, export, search, login, logout

    resource_type: Mapped[str] = mapped_column(String(30), index=True)
    # claim, member, provider, plan, eob, authorization, appeal, report
    resource_id: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)

    description: Mapped[str] = mapped_column(Text)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON of changed fields

    phi_accessed: Mapped[bool] = mapped_column(Boolean, default=False)
    break_glass: Mapped[bool] = mapped_column(Boolean, default=False)
    break_glass_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    request_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    session_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    success: Mapped[bool] = mapped_column(Boolean, default=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class ConfigChangeLog(Base):
    """Tracks all configuration changes (rules, plans, fee schedules) with full before/after."""

    __tablename__ = "config_change_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    config_type: Mapped[str] = mapped_column(String(30))
    # rule, plan, fee_schedule, benefit, provider_contract, system_setting
    config_id: Mapped[str] = mapped_column(String(50))
    config_version: Mapped[int] = mapped_column(Integer, default=1)

    changed_by: Mapped[str] = mapped_column(String(50))
    change_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    change_ticket: Mapped[str | None] = mapped_column(String(50), nullable=True)

    before_value: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON snapshot
    after_value: Mapped[str] = mapped_column(Text)  # JSON snapshot
    diff: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON diff

    effective_date: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String(50), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
