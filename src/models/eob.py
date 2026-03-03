from datetime import date, datetime
from sqlalchemy import String, Float, Date, DateTime, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.database import Base


class ExplanationOfBenefits(Base):
    __tablename__ = "explanation_of_benefits"

    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    claim_id: Mapped[str] = mapped_column(String(30), unique=True)

    member_id: Mapped[str] = mapped_column(String(20))
    member_name: Mapped[str] = mapped_column(String(200))
    plan_name: Mapped[str] = mapped_column(String(200))
    plan_id: Mapped[str] = mapped_column(String(20))

    provider_name: Mapped[str] = mapped_column(String(200))
    provider_npi: Mapped[str] = mapped_column(String(10))
    service_date: Mapped[date] = mapped_column(Date)

    total_charges: Mapped[float] = mapped_column(Float)
    plan_discount: Mapped[float] = mapped_column(Float, default=0.0)
    allowed_amount: Mapped[float] = mapped_column(Float)

    applied_to_deductible: Mapped[float] = mapped_column(Float, default=0.0)
    copay: Mapped[float] = mapped_column(Float, default=0.0)
    coinsurance: Mapped[float] = mapped_column(Float, default=0.0)
    member_responsibility: Mapped[float] = mapped_column(Float)
    plan_paid: Mapped[float] = mapped_column(Float)

    deductible_ytd: Mapped[float] = mapped_column(Float, default=0.0)
    deductible_remaining: Mapped[float] = mapped_column(Float, default=0.0)
    oop_ytd: Mapped[float] = mapped_column(Float, default=0.0)
    oop_remaining: Mapped[float] = mapped_column(Float, default=0.0)

    status: Mapped[str] = mapped_column(String(30))
    denial_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)

    line_details: Mapped[str | None] = mapped_column(Text, nullable=True)

    generated_date: Mapped[date] = mapped_column(Date, default=date.today)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    claim: Mapped["Claim"] = relationship(
        "Claim", back_populates="eob", foreign_keys="[Claim.eob_id]"
    )
