from datetime import date, datetime
from sqlalchemy import String, Float, Date, DateTime, ForeignKey, Boolean, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.database import Base


class PriorAuthorization(Base):
    __tablename__ = "prior_authorizations"

    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    member_id: Mapped[str] = mapped_column(String(20), ForeignKey("members.id"))
    provider_npi: Mapped[str] = mapped_column(String(10), ForeignKey("providers.npi"))
    requesting_provider_npi: Mapped[str | None] = mapped_column(String(10), nullable=True)

    status: Mapped[str] = mapped_column(String(30), default="pending")
    urgency: Mapped[str] = mapped_column(String(20), default="standard")  # standard, urgent, retrospective
    auth_type: Mapped[str] = mapped_column(String(30), default="prior_auth")  # prior_auth, concurrent, retrospective

    primary_icd10: Mapped[str] = mapped_column(String(10))
    secondary_icd10: Mapped[str | None] = mapped_column(String(10), nullable=True)
    requested_cpt_codes: Mapped[str] = mapped_column(Text)  # comma-separated
    requested_service_category: Mapped[str] = mapped_column(String(50))

    clinical_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    medical_necessity_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    requested_units: Mapped[int] = mapped_column(Integer, default=1)
    approved_units: Mapped[int | None] = mapped_column(Integer, nullable=True)
    requested_visits: Mapped[int] = mapped_column(Integer, default=1)
    approved_visits: Mapped[int | None] = mapped_column(Integer, nullable=True)

    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0)
    approved_amount: Mapped[float | None] = mapped_column(Float, nullable=True)

    service_start_date: Mapped[date] = mapped_column(Date)
    service_end_date: Mapped[date] = mapped_column(Date)
    decision_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiration_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    denial_reason_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    reviewer_id: Mapped[str | None] = mapped_column(String(20), nullable=True)
    review_type: Mapped[str] = mapped_column(String(20), default="auto")  # auto, clinical, peer, iro

    place_of_service: Mapped[str] = mapped_column(String(5), default="11")
    facility_npi: Mapped[str | None] = mapped_column(String(10), nullable=True)

    used_units: Mapped[int] = mapped_column(Integer, default=0)
    used_visits: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    @property
    def is_expired(self) -> bool:
        if self.expiration_date:
            return date.today() > self.expiration_date
        return False

    @property
    def remaining_units(self) -> int:
        if self.approved_units is None:
            return 0
        return max(0, self.approved_units - self.used_units)

    @property
    def remaining_visits(self) -> int:
        if self.approved_visits is None:
            return 0
        return max(0, self.approved_visits - self.used_visits)

    def is_valid_for_claim(self, service_date: date, cpt_code: str) -> bool:
        if self.status != "approved":
            return False
        if self.is_expired:
            return False
        if service_date < self.service_start_date or service_date > self.service_end_date:
            return False
        approved_codes = {c.strip() for c in self.requested_cpt_codes.split(",")}
        if cpt_code not in approved_codes:
            return False
        if self.remaining_visits <= 0 and self.remaining_units <= 0:
            return False
        return True


class Referral(Base):
    __tablename__ = "referrals"

    id: Mapped[str] = mapped_column(String(30), primary_key=True)
    member_id: Mapped[str] = mapped_column(String(20), ForeignKey("members.id"))
    referring_provider_npi: Mapped[str] = mapped_column(String(10))
    referred_to_provider_npi: Mapped[str | None] = mapped_column(String(10), nullable=True)
    referred_to_specialty: Mapped[str] = mapped_column(String(100))

    primary_icd10: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[str] = mapped_column(String(20), default="active")
    authorized_visits: Mapped[int] = mapped_column(Integer, default=1)
    used_visits: Mapped[int] = mapped_column(Integer, default=0)

    effective_date: Mapped[date] = mapped_column(Date)
    expiration_date: Mapped[date] = mapped_column(Date)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    @property
    def remaining_visits(self) -> int:
        return max(0, self.authorized_visits - self.used_visits)
