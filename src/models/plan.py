from datetime import date, datetime
from sqlalchemy import String, Float, Date, DateTime, ForeignKey, Boolean, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.database import Base


class Plan(Base):
    __tablename__ = "plans"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    plan_type: Mapped[str] = mapped_column(String(10))  # HMO, PPO, EPO, POS, HDHP
    metal_tier: Mapped[str] = mapped_column(String(20), nullable=True)  # bronze/silver/gold/platinum
    plan_year: Mapped[int] = mapped_column(Integer)

    # in-network cost sharing
    in_network_deductible_individual: Mapped[float] = mapped_column(Float, default=0.0)
    in_network_deductible_family: Mapped[float] = mapped_column(Float, default=0.0)
    in_network_oop_max_individual: Mapped[float] = mapped_column(Float, default=0.0)
    in_network_oop_max_family: Mapped[float] = mapped_column(Float, default=0.0)
    in_network_coinsurance: Mapped[float] = mapped_column(Float, default=0.20)  # member pays %
    in_network_copay_pcp: Mapped[float] = mapped_column(Float, default=25.0)
    in_network_copay_specialist: Mapped[float] = mapped_column(Float, default=50.0)
    in_network_copay_er: Mapped[float] = mapped_column(Float, default=250.0)
    in_network_copay_urgent_care: Mapped[float] = mapped_column(Float, default=75.0)

    # out-of-network cost sharing
    oon_deductible_individual: Mapped[float] = mapped_column(Float, default=0.0)
    oon_deductible_family: Mapped[float] = mapped_column(Float, default=0.0)
    oon_oop_max_individual: Mapped[float] = mapped_column(Float, default=0.0)
    oon_oop_max_family: Mapped[float] = mapped_column(Float, default=0.0)
    oon_coinsurance: Mapped[float] = mapped_column(Float, default=0.40)

    # plan limits
    annual_benefit_maximum: Mapped[float | None] = mapped_column(Float, nullable=True)
    lifetime_maximum: Mapped[float | None] = mapped_column(Float, nullable=True)
    preventive_covered_100: Mapped[bool] = mapped_column(Boolean, default=True)

    effective_date: Mapped[date] = mapped_column(Date)
    termination_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    members: Mapped[list["Member"]] = relationship("Member", back_populates="plan")
    benefits: Mapped[list["PlanBenefit"]] = relationship(
        "PlanBenefit", back_populates="plan", cascade="all, delete-orphan"
    )


class PlanBenefit(Base):
    """Maps specific service categories to plan-level benefit rules."""

    __tablename__ = "plan_benefits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plan_id: Mapped[str] = mapped_column(String(20), ForeignKey("plans.id"))
    service_category: Mapped[str] = mapped_column(String(50))
    requires_prior_auth: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_referral: Mapped[bool] = mapped_column(Boolean, default=False)
    is_covered: Mapped[bool] = mapped_column(Boolean, default=True)
    visit_limit_per_year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dollar_limit_per_year: Mapped[float | None] = mapped_column(Float, nullable=True)
    waiting_period_days: Mapped[int] = mapped_column(Integer, default=0)
    copay_override: Mapped[float | None] = mapped_column(Float, nullable=True)
    coinsurance_override: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    plan: Mapped["Plan"] = relationship("Plan", back_populates="benefits")
