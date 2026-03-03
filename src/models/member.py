from datetime import date, datetime
from sqlalchemy import String, Float, Date, DateTime, ForeignKey, Boolean, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.database import Base


class Member(Base):
    __tablename__ = "members"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    date_of_birth: Mapped[date] = mapped_column(Date)
    gender: Mapped[str] = mapped_column(String(1))
    ssn_last_four: Mapped[str] = mapped_column(String(4), nullable=True)

    address_line1: Mapped[str] = mapped_column(String(200), nullable=True)
    address_line2: Mapped[str | None] = mapped_column(String(200), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=True)
    state: Mapped[str] = mapped_column(String(2), nullable=True)
    zip_code: Mapped[str] = mapped_column(String(10), nullable=True)

    plan_id: Mapped[str] = mapped_column(String(20), ForeignKey("plans.id"))
    group_number: Mapped[str] = mapped_column(String(20), nullable=True)
    subscriber_id: Mapped[str] = mapped_column(String(20), nullable=True)
    relationship_to_subscriber: Mapped[str] = mapped_column(String(20), default="self")

    effective_date: Mapped[date] = mapped_column(Date)
    termination_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    pcp_provider_id: Mapped[str | None] = mapped_column(
        String(20), ForeignKey("providers.npi"), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    plan: Mapped["Plan"] = relationship("Plan", back_populates="members")
    accumulators: Mapped[list["MemberAccumulator"]] = relationship(
        "MemberAccumulator", back_populates="member", cascade="all, delete-orphan"
    )
    claims: Mapped[list["Claim"]] = relationship("Claim", back_populates="member")

    @property
    def age(self) -> int:
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    def is_eligible(self, service_date: date) -> bool:
        if not self.is_active:
            return False
        if service_date < self.effective_date:
            return False
        if self.termination_date and service_date > self.termination_date:
            return False
        return True


class MemberAccumulator(Base):
    """Tracks year-to-date spend toward deductible, OOP max, etc."""

    __tablename__ = "member_accumulators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_id: Mapped[str] = mapped_column(String(20), ForeignKey("members.id"))
    plan_year: Mapped[int] = mapped_column(Integer)
    accumulator_type: Mapped[str] = mapped_column(String(30))
    network_tier: Mapped[str] = mapped_column(String(20), default="in_network")
    accumulated_amount: Mapped[float] = mapped_column(Float, default=0.0)
    limit_amount: Mapped[float] = mapped_column(Float)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    member: Mapped["Member"] = relationship("Member", back_populates="accumulators")

    @property
    def remaining(self) -> float:
        return max(0.0, self.limit_amount - self.accumulated_amount)

    @property
    def is_met(self) -> bool:
        return self.accumulated_amount >= self.limit_amount
