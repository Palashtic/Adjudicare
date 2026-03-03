from datetime import date, datetime
from sqlalchemy import String, Float, Date, DateTime, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.database import Base


class Claim(Base):
    __tablename__ = "claims"

    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    member_id: Mapped[str] = mapped_column(String(20), ForeignKey("members.id"))
    provider_npi: Mapped[str] = mapped_column(String(10), ForeignKey("providers.npi"))
    claim_type: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(30), default="submitted")

    service_date: Mapped[date] = mapped_column(Date)
    submission_date: Mapped[date] = mapped_column(Date, default=date.today)
    adjudication_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    place_of_service: Mapped[str] = mapped_column(String(5), default="11")
    primary_icd10: Mapped[str] = mapped_column(String(10))
    secondary_icd10: Mapped[str | None] = mapped_column(String(10), nullable=True)
    tertiary_icd10: Mapped[str | None] = mapped_column(String(10), nullable=True)

    total_charge_amount: Mapped[float] = mapped_column(Float, default=0.0)
    allowed_amount: Mapped[float] = mapped_column(Float, default=0.0)
    paid_amount: Mapped[float] = mapped_column(Float, default=0.0)
    member_responsibility: Mapped[float] = mapped_column(Float, default=0.0)
    copay_amount: Mapped[float] = mapped_column(Float, default=0.0)
    coinsurance_amount: Mapped[float] = mapped_column(Float, default=0.0)
    deductible_amount: Mapped[float] = mapped_column(Float, default=0.0)

    network_status: Mapped[str] = mapped_column(String(20), default="in_network")
    is_preventive: Mapped[bool] = mapped_column(default=False)
    prior_auth_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    referral_number: Mapped[str | None] = mapped_column(String(30), nullable=True)

    fraud_score: Mapped[float] = mapped_column(Float, default=0.0)
    fraud_flags: Mapped[str | None] = mapped_column(Text, nullable=True)
    denial_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)
    denial_code: Mapped[str | None] = mapped_column(String(10), nullable=True)

    eob_id: Mapped[str | None] = mapped_column(
        String(30), ForeignKey("explanation_of_benefits.id"), nullable=True
    )

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    member: Mapped["Member"] = relationship("Member", back_populates="claims")
    lines: Mapped[list["ClaimLine"]] = relationship(
        "ClaimLine", back_populates="claim", cascade="all, delete-orphan"
    )
    eob: Mapped["ExplanationOfBenefits"] = relationship(
        "ExplanationOfBenefits", back_populates="claim"
    )


class ClaimLine(Base):
    __tablename__ = "claim_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_id: Mapped[str] = mapped_column(String(30), ForeignKey("claims.id"))
    line_number: Mapped[int] = mapped_column(Integer)

    cpt_code: Mapped[str] = mapped_column(String(10))
    modifier: Mapped[str | None] = mapped_column(String(10), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    units: Mapped[str] = mapped_column(String(10), default="UN")

    charge_amount: Mapped[float] = mapped_column(Float, default=0.0)
    allowed_amount: Mapped[float] = mapped_column(Float, default=0.0)
    paid_amount: Mapped[float] = mapped_column(Float, default=0.0)

    icd10_pointer: Mapped[str] = mapped_column(String(10), default="1")
    place_of_service: Mapped[str] = mapped_column(String(5), default="11")
    rendering_provider_npi: Mapped[str | None] = mapped_column(String(10), nullable=True)

    adjudication_status: Mapped[str] = mapped_column(String(30), default="pending")
    denial_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)

    claim: Mapped["Claim"] = relationship("Claim", back_populates="lines")
