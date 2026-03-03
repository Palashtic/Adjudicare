"""
835 Electronic Remittance Advice generation.
Aggregates paid claims by provider and generates X12 835 format output.
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from src.models.claim import Claim, ClaimLine
from src.models.member import Member
from src.models.plan import Plan
from src.models.provider import Provider

logger = logging.getLogger(__name__)


@dataclass
class ClaimPaymentDetail:
    """Payment detail for a single claim within remittance advice."""

    claim_id: str
    member_id: str
    member_name: str
    service_date: date
    total_charges: float
    allowed_amount: float
    paid_amount: float
    member_responsibility: float
    adjustment_reason_codes: list[dict[str, str | float]]


@dataclass
class RemittanceAdvice:
    """Remittance advice aggregating claims for a provider."""

    ra_id: str
    provider_npi: str
    provider_name: str
    payment_date: date
    total_paid: float
    total_claims: int
    claim_payments: list[ClaimPaymentDetail]
    payment_method: str  # check | eft
    check_number: str | None


class RemittanceGenerator:
    """Generates 835 Electronic Remittance Advice from paid claims."""

    def __init__(self, db: Session):
        self.db = db

    def generate_remittance(
        self,
        provider_npi: str,
        date_from: date,
        date_to: date,
        payment_method: str = "eft",
        check_number: str | None = None,
    ) -> RemittanceAdvice | None:
        """Aggregate all paid claims for a provider within date range."""
        try:
            provider = self.db.query(Provider).filter(Provider.npi == provider_npi).first()
            if not provider:
                logger.warning("Provider %s not found for remittance", provider_npi)
                return None

            provider_name = (
                provider.organization_name
                or f"{provider.first_name or ''} {provider.last_name or ''}".strip()
                or provider_npi
            )

            claims = (
                self.db.query(Claim)
                .filter(
                    Claim.provider_npi == provider_npi,
                    Claim.status == "paid",
                    Claim.adjudication_date >= date_from,
                    Claim.adjudication_date <= date_to,
                )
                .all()
            )

            if not claims:
                logger.info("No paid claims for provider %s in date range", provider_npi)
                return RemittanceAdvice(
                    ra_id=str(uuid.uuid4()),
                    provider_npi=provider_npi,
                    provider_name=provider_name,
                    payment_date=date.today(),
                    total_paid=0.0,
                    total_claims=0,
                    claim_payments=[],
                    payment_method=payment_method,
                    check_number=check_number,
                )

            claim_payments: list[ClaimPaymentDetail] = []
            total_paid = 0.0

            for claim in claims:
                member = self.db.query(Member).filter(Member.id == claim.member_id).first()
                member_name = (
                    f"{member.first_name} {member.last_name}" if member else claim.member_id
                )

                # Build adjustment reason codes (simplified - e.g., deductible, coinsurance)
                adj_codes: list[dict[str, str | float]] = []
                if claim.deductible_amount > 0:
                    adj_codes.append(
                        {
                            "group_code": "PR",
                            "reason_code": "1",
                            "amount": -claim.deductible_amount,
                        }
                    )
                if claim.coinsurance_amount > 0:
                    adj_codes.append(
                        {
                            "group_code": "PR",
                            "reason_code": "2",
                            "amount": -claim.coinsurance_amount,
                        }
                    )
                if claim.copay_amount > 0:
                    adj_codes.append(
                        {
                            "group_code": "PR",
                            "reason_code": "3",
                            "amount": -claim.copay_amount,
                        }
                    )

                detail = ClaimPaymentDetail(
                    claim_id=claim.id,
                    member_id=claim.member_id,
                    member_name=member_name,
                    service_date=claim.service_date,
                    total_charges=claim.total_charge_amount,
                    allowed_amount=claim.allowed_amount,
                    paid_amount=claim.paid_amount,
                    member_responsibility=claim.member_responsibility,
                    adjustment_reason_codes=adj_codes,
                )
                claim_payments.append(detail)
                total_paid += claim.paid_amount

            ra = RemittanceAdvice(
                ra_id=str(uuid.uuid4()),
                provider_npi=provider_npi,
                provider_name=provider_name,
                payment_date=date.today(),
                total_paid=total_paid,
                total_claims=len(claim_payments),
                claim_payments=claim_payments,
                payment_method=payment_method,
                check_number=check_number,
            )
            logger.info(
                "Generated remittance %s for provider %s: %d claims, $%.2f",
                ra.ra_id,
                provider_npi,
                ra.total_claims,
                ra.total_paid,
            )
            return ra
        except Exception as e:
            logger.exception("Failed to generate remittance for %s: %s", provider_npi, e)
            return None

    def generate_835_text(self, remittance: RemittanceAdvice) -> str:
        """Generate X12 835 format text (simplified but structurally correct)."""
        segments: list[str] = []
        sep = "~"
        elem_sep = "*"
        now = datetime.utcnow()

        # ISA - Interchange Control Header
        control_num = str(uuid.uuid4().int)[:9].zfill(9)
        isa = (
            f"ISA{elem_sep}00{elem_sep}{'':<10}{elem_sep}00{elem_sep}{'':<10}{elem_sep}"
            f"ZZ{elem_sep}{'PAYER':<15}{elem_sep}ZZ{elem_sep}{'PROVIDER':<15}{elem_sep}"
            f"{now.strftime('%y%m%d')}{elem_sep}{now.strftime('%H%M')}{elem_sep}"
            f"^{elem_sep}00501{elem_sep}{control_num}{elem_sep}0{elem_sep}P{elem_sep}:"
        )
        segments.append(isa)

        # GS - Functional Group Header
        gs_control = str(uuid.uuid4().int)[:9].zfill(9)
        segments.append(
            f"GS{elem_sep}HP{elem_sep}SENDER{elem_sep}RECEIVER{elem_sep}"
            f"{now.strftime('%Y%m%d')}{elem_sep}{now.strftime('%H%M')}{elem_sep}"
            f"{gs_control}{elem_sep}X{elem_sep}005010X221A1"
        )

        # ST - Transaction Set Header
        st_control = str(uuid.uuid4().int)[:9].zfill(9)
        segments.append(f"ST{elem_sep}835{elem_sep}{st_control}")

        # BPR - Financial Information
        pay_method = "ACH" if remittance.payment_method == "eft" else "CHK"
        segments.append(
            f"BPR{elem_sep}I{elem_sep}{remittance.total_paid:.2f}{elem_sep}C{elem_sep}"
            f"{pay_method}{elem_sep}**********{elem_sep}DA{elem_sep}"
            f"{remittance.check_number or '':<9}{elem_sep}"
            f"{remittance.payment_date.strftime('%Y%m%d')}{elem_sep}"
        )

        # TRN - Reassociation Trace Number
        segments.append(f"TRN{elem_sep}1{elem_sep}{remittance.ra_id[:50]:<50}{elem_sep}")

        # N1 - Payer/Payee
        segments.append(f"N1{elem_sep}PR{elem_sep}PAYER NAME")
        segments.append(f"N1{elem_sep}PE{elem_sep}{remittance.provider_name}{elem_sep}XV{elem_sep}{remittance.provider_npi}")

        # LX - Loop for claims
        for lx_num, cp in enumerate(remittance.claim_payments, start=1):
            segments.append(f"LX{elem_sep}{lx_num}")
            # CLP - Claim Payment Information
            # CLP*claim_id*amount*allowed*paid*responsibility*claim_status*claim_type
            segments.append(
                f"CLP{elem_sep}{cp.claim_id}{elem_sep}{cp.paid_amount:.2f}{elem_sep}"
                f"{cp.allowed_amount:.2f}{elem_sep}{cp.member_responsibility:.2f}{elem_sep}"
                f"21{elem_sep}{cp.member_id}{elem_sep}11{elem_sep}{cp.service_date.strftime('%Y%m%d')}"
            )
            # SVC - Service Payment Information (simplified - one per claim)
            segments.append(
                f"SVC{elem_sep}HC:{cp.claim_id[:50]}{elem_sep}{cp.paid_amount:.2f}{elem_sep}"
                f"{cp.allowed_amount:.2f}{elem_sep}"
            )
            for adj in cp.adjustment_reason_codes:
                segments.append(
                    f"CAS{elem_sep}{adj.get('group_code', 'PR')}{elem_sep}"
                    f"{adj.get('reason_code', '')}{elem_sep}{adj.get('amount', 0):.2f}"
                )

        # SE - Transaction Set Trailer (count segments from ST through SE inclusive)
        st_idx = next(i for i, s in enumerate(segments) if s.startswith("ST"))
        se_count = len(segments) - st_idx + 1
        segments.append(f"SE{elem_sep}{se_count}{elem_sep}{st_control}")

        # GE - Functional Group Trailer
        segments.append(f"GE{elem_sep}1{elem_sep}{gs_control}")

        # IEA - Interchange Control Trailer
        segments.append(f"IEA{elem_sep}1{elem_sep}{control_num}")

        return sep.join(segments)

    def generate_all_remittances(
        self,
        date_from: date,
        date_to: date,
        payment_method: str = "eft",
    ) -> list[RemittanceAdvice]:
        """Generate remittance advice for all providers with paid claims in date range."""
        try:
            provider_npis = (
                self.db.query(Claim.provider_npi)
                .filter(
                    Claim.status == "paid",
                    Claim.adjudication_date >= date_from,
                    Claim.adjudication_date <= date_to,
                )
                .distinct()
                .all()
            )
            results: list[RemittanceAdvice] = []
            for (npi,) in provider_npis:
                ra = self.generate_remittance(
                    provider_npi=npi,
                    date_from=date_from,
                    date_to=date_to,
                    payment_method=payment_method,
                )
                if ra and ra.total_claims > 0:
                    results.append(ra)
            logger.info(
                "Generated %d remittances for date range %s to %s",
                len(results),
                date_from,
                date_to,
            )
            return results
        except Exception as e:
            logger.exception("Failed to generate all remittances: %s", e)
            return []
