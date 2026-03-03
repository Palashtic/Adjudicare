from datetime import date, datetime
from sqlalchemy import String, Float, Date, DateTime, Boolean, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.db.database import Base


class Provider(Base):
    __tablename__ = "providers"

    npi: Mapped[str] = mapped_column(String(10), primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str] = mapped_column(String(100), nullable=True)
    organization_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    provider_type: Mapped[str] = mapped_column(String(50))  # physician, facility, lab, pharmacy
    specialty: Mapped[str] = mapped_column(String(100), nullable=True)
    taxonomy_code: Mapped[str] = mapped_column(String(20), nullable=True)

    address_line1: Mapped[str] = mapped_column(String(200), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=True)
    state: Mapped[str] = mapped_column(String(2), nullable=True)
    zip_code: Mapped[str] = mapped_column(String(10), nullable=True)
    phone: Mapped[str] = mapped_column(String(15), nullable=True)

    network_status: Mapped[str] = mapped_column(String(20), default="in_network")
    network_tier: Mapped[str] = mapped_column(String(20), default="tier1")
    contracted_rate_modifier: Mapped[float] = mapped_column(Float, default=1.0)

    accepting_new_patients: Mapped[bool] = mapped_column(Boolean, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    credentialing_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    contract_effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    contract_termination_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    average_claim_amount: Mapped[float] = mapped_column(Float, default=0.0)
    total_claims_count: Mapped[int] = mapped_column(Integer, default=0)
    fraud_score: Mapped[float] = mapped_column(Float, default=0.0)

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def is_contracted(self, service_date: date) -> bool:
        if not self.is_active:
            return False
        if self.contract_effective_date and service_date < self.contract_effective_date:
            return False
        if self.contract_termination_date and service_date > self.contract_termination_date:
            return False
        return True
