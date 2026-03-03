"""
EDI 837 Professional (837P) claim parser for ANSI X12 transaction sets.

Parses healthcare claims from 837P format and converts them to ClaimCreate schema format.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
import logging
import re

logger = logging.getLogger(__name__)


@dataclass
class EDI837ClaimLine:
    """Single service line from an 837P claim."""

    cpt_code: str
    modifier: str | None = None
    quantity: int = 1
    charge_amount: float = 0.0
    icd10_pointer: str = "1"
    place_of_service: str = "11"
    rendering_provider_npi: str | None = None


@dataclass
class EDI837Claim:
    """Parsed 837P claim data matching ClaimCreate schema fields."""

    member_id: str
    provider_npi: str
    service_date: date
    primary_icd10: str
    secondary_icd10: str | None = None
    tertiary_icd10: str | None = None
    place_of_service: str = "11"
    prior_auth_number: str | None = None
    referral_number: str | None = None
    lines: list[EDI837ClaimLine] = field(default_factory=list)


@dataclass
class ParseResult:
    """Result of parsing EDI 837 text."""

    success: bool
    claims: list[EDI837Claim] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    segment_count: int = 0
    transaction_count: int = 0


class EDI837Parser:
    """Parser for ANSI X12 837P (Professional) transaction sets."""

    DEFAULT_SEGMENT_DELIMITER = "~"
    DEFAULT_ELEMENT_DELIMITER = "*"
    DEFAULT_COMPONENT_DELIMITER = ":"

    def __init__(
        self,
        segment_delimiter: str = "~",
        element_delimiter: str = "*",
        component_delimiter: str = ":",
    ):
        self.segment_delimiter = segment_delimiter
        self.element_delimiter = element_delimiter
        self.component_delimiter = component_delimiter

    def _split_segments(self, edi_text: str) -> list[list[str]]:
        """Split EDI text into segments and elements."""
        if not edi_text or not edi_text.strip():
            return []

        segments = []
        for seg in edi_text.strip().split(self.segment_delimiter):
            seg = seg.strip()
            if seg:
                elements = seg.split(self.element_delimiter)
                segments.append(elements)
        return segments

    def _extract_delimiters_from_isa(self, elements: list[str]) -> None:
        """Extract delimiters from ISA segment if present."""
        if len(elements) >= 16:
            # ISA element 16 contains component_sep^segment_term (e.g., :^~)
            last_elem = elements[15] if len(elements) > 15 else elements[-1]
            if len(last_elem) >= 2:
                self.component_delimiter = last_elem[0]
                # Segment terminator is typically the last char of the segment
            if len(last_elem) >= 3:
                self.segment_delimiter = last_elem[-1]

    def _safe_date(self, dtp_value: str) -> date | None:
        """Parse DTP date value (D8 = YYYYMMDD, RD8 = date range)."""
        if not dtp_value:
            return None
        dtp_value = dtp_value.strip()
        # Handle D8 format (YYYYMMDD)
        if len(dtp_value) >= 8 and dtp_value[:8].isdigit():
            try:
                return date(
                    int(dtp_value[0:4]),
                    int(dtp_value[4:6]),
                    int(dtp_value[6:8]),
                )
            except ValueError:
                pass
        # Handle date range RD8 - take start date
        if "-" in dtp_value and len(dtp_value) > 9:
            start = dtp_value.split("-")[0]
            if len(start) >= 8 and start[:8].isdigit():
                try:
                    return date(
                        int(start[0:4]), int(start[4:6]), int(start[6:8])
                    )
                except ValueError:
                    pass
        return None

    def _parse_sv1_cpt(self, sv1_01: str) -> tuple[str, str | None]:
        """Parse SV1 first element (e.g., HC:99213 or HC:99213:26) for CPT and modifier."""
        if not sv1_01:
            return ("", None)
        parts = sv1_01.split(self.component_delimiter)
        cpt = ""
        modifier = None
        # HC:99213 or HC:99213:26 - qualifier:code or qualifier:code:modifier
        if len(parts) >= 2:
            cpt = parts[1].strip()
        if len(parts) >= 3:
            modifier = parts[2].strip() or None
        return (cpt, modifier)

    def _parse_hi_icd10(self, hi_elements: list[str]) -> list[str]:
        """Parse HI segment for ICD-10 diagnosis codes. ABK = ICD-10 qualifier."""
        codes: list[str] = []
        for elem in hi_elements[1:]:  # Skip HI
            if not elem:
                continue
            elem = elem.strip()
            # Format: ABK:E11.9 or BF:ABK:E11.9 (composite)
            if "ABK" + self.component_delimiter in elem:
                idx = elem.index("ABK" + self.component_delimiter) + 4
                rest = elem[idx:]
                code = rest.split(self.component_delimiter)[0].strip()
                if code and code not in codes:
                    codes.append(code)
            elif self.component_delimiter in elem:
                parts = elem.split(self.component_delimiter)
                if len(parts) >= 2 and parts[0] == "ABK":
                    code = parts[1].strip()
                    if code and code not in codes:
                        codes.append(code)
            elif re.match(r"^[A-Z]\d{2}(\.\d{1,4})?$", elem) and elem not in codes:
                codes.append(elem)
        return codes[:10]  # Limit to reasonable count

    def parse(self, edi_text: str) -> ParseResult:
        """
        Parse EDI 837P text into claims.

        Args:
            edi_text: Raw EDI transaction set text.

        Returns:
            ParseResult with claims, errors, and counts.
        """
        errors: list[str] = []
        claims: list[EDI837Claim] = []

        try:
            segments = self._split_segments(edi_text)
        except Exception as e:
            logger.exception("Failed to split EDI segments")
            return ParseResult(
                success=False,
                errors=[f"Segment split failed: {e}"],
                segment_count=0,
                transaction_count=0,
            )

        if not segments:
            return ParseResult(
                success=False,
                errors=["No segments found in EDI text"],
                segment_count=0,
                transaction_count=0,
            )

        # Detect delimiters from ISA
        for seg in segments:
            if seg and seg[0] == "ISA":
                self._extract_delimiters_from_isa(seg)
                break

        # State while iterating
        current_claim: EDI837Claim | None = None
        current_lines: list[EDI837ClaimLine] = []
        provider_npi = ""
        member_id = ""
        service_date: date | None = None
        icd10_codes: list[str] = []
        place_of_service = "11"
        prior_auth: str | None = None
        referral: str | None = None
        transaction_count = 0

        for seg in segments:
            if not seg or not seg[0]:
                continue

            seg_id = seg[0]

            if seg_id == "ISA":
                pass  # Delimiters extracted above
            elif seg_id == "GS":
                pass  # Functional group
            elif seg_id == "ST":
                if len(seg) >= 2 and seg[1] == "837":
                    transaction_count += 1
                else:
                    logger.warning("ST segment is not 837: %s", seg[1] if len(seg) > 1 else "")
            elif seg_id == "BHT":
                pass
            elif seg_id == "HL":
                pass  # Could track hierarchy for multi-claim
            elif seg_id == "NM1":
                # 85=Billing provider, IL=Subscriber, QC=Patient; NPI/member from REF
                pass
            elif seg_id == "REF":
                if len(seg) < 3:
                    continue
                ref_qual = seg[1] if len(seg) > 1 else ""
                ref_val = seg[2] if len(seg) > 2 else ""
                if ref_qual == "0B" or ref_qual == "XX":
                    provider_npi = ref_val.strip()
                elif ref_qual in ("1L", "Y4", "EJ", "SY"):
                    member_id = ref_val.strip()
                elif ref_qual == "G1":
                    prior_auth = ref_val.strip() or None
                elif ref_qual == "9F":
                    referral = ref_val.strip() or None
            elif seg_id == "CLM":
                # Flush previous claim if any
                if current_claim:
                    current_claim.lines = current_lines.copy()
                    if current_claim.member_id or current_claim.provider_npi or current_claim.lines:
                        claims.append(current_claim)
                # Start new claim
                place_of_service = "11"
                if len(seg) >= 5 and seg[4]:
                    place_of_service = seg[4][:5] if seg[4] else "11"
                current_lines = []
                current_claim = EDI837Claim(
                    member_id=member_id or "",
                    provider_npi=provider_npi or "",
                    service_date=service_date or date.today(),
                    primary_icd10=icd10_codes[0] if icd10_codes else "",
                    secondary_icd10=icd10_codes[1] if len(icd10_codes) > 1 else None,
                    tertiary_icd10=icd10_codes[2] if len(icd10_codes) > 2 else None,
                    place_of_service=place_of_service,
                    prior_auth_number=prior_auth,
                    referral_number=referral,
                    lines=[],
                )
            elif seg_id == "DTP":
                if len(seg) >= 3:
                    qual = seg[1] if len(seg) > 1 else ""
                    # DTP*472*D8*YYYYMMDD - date in seg[3]; or DTP*472*D8YYYYMMDD in seg[2]
                    val = seg[3] if len(seg) > 3 else seg[2]
                    if qual == "472":  # Service date
                        parsed = self._safe_date(val)
                        if parsed:
                            service_date = parsed
                            if current_claim:
                                current_claim.service_date = parsed
            elif seg_id == "HI":
                icd10_codes = self._parse_hi_icd10(seg)
                if current_claim and icd10_codes:
                    current_claim.primary_icd10 = icd10_codes[0]
                    current_claim.secondary_icd10 = icd10_codes[1] if len(icd10_codes) > 1 else None
                    current_claim.tertiary_icd10 = icd10_codes[2] if len(icd10_codes) > 2 else None
            elif seg_id == "SV1":
                if len(seg) >= 2:
                    cpt, modifier = self._parse_sv1_cpt(seg[1])
                    charge = 0.0
                    qty = 1
                    pos = "11"
                    if len(seg) >= 3:
                        try:
                            charge = float(seg[2])
                        except (ValueError, TypeError):
                            charge = 0.0
                    if len(seg) >= 5:
                        try:
                            qty = int(float(seg[4]))
                        except (ValueError, TypeError):
                            qty = 1
                    if len(seg) >= 6 and seg[5]:
                        pos = str(seg[5])[:5]
                    if cpt:
                        line = EDI837ClaimLine(
                            cpt_code=cpt[:5],
                            modifier=modifier,
                            quantity=max(1, qty),
                            charge_amount=max(0.0, charge),
                            place_of_service=pos,
                        )
                        current_lines.append(line)
            elif seg_id == "SE":
                pass  # Transaction set trailer
            elif seg_id in ("GE", "IEA"):
                pass  # Group/interchange trailers

        # Flush last claim
        if current_claim:
            current_claim.lines = current_lines.copy()
            if (
                current_claim.member_id or current_claim.provider_npi
            ) and current_claim.lines:
                claims.append(current_claim)
            elif current_claim.lines and (not current_claim.member_id or not current_claim.provider_npi):
                errors.append("Claim missing member_id or provider_npi; using placeholder")
                if not current_claim.member_id:
                    current_claim.member_id = "UNKNOWN"
                if not current_claim.provider_npi:
                    current_claim.provider_npi = "0000000000"
                claims.append(current_claim)

        # Validation
        for c in claims:
            if not c.primary_icd10:
                errors.append("Claim missing primary_icd10")
            if len(c.lines) == 0:
                errors.append("Claim has no service lines")

        success = len(claims) > 0 and len(errors) == 0
        if errors:
            logger.warning("Parse completed with errors: %s", errors)

        return ParseResult(
            success=success,
            claims=claims,
            errors=errors,
            segment_count=len(segments),
            transaction_count=transaction_count,
        )

    def to_claim_create(self, edi_claim: EDI837Claim) -> dict:
        """
        Convert EDI837Claim to dict matching ClaimCreate schema.

        Args:
            edi_claim: Parsed EDI claim.

        Returns:
            Dict with keys: member_id, provider_npi, service_date, primary_icd10,
            secondary_icd10, tertiary_icd10, place_of_service, prior_auth_number,
            referral_number, lines (list of line dicts).
        """
        service_date_val = edi_claim.service_date
        if isinstance(service_date_val, datetime):
            service_date_val = service_date_val.date()

        lines_data = []
        for line in edi_claim.lines:
            line_dict = {
                "cpt_code": line.cpt_code[:5],
                "charge_amount": line.charge_amount,
                "quantity": line.quantity,
                "icd10_pointer": line.icd10_pointer,
                "place_of_service": line.place_of_service,
                "rendering_provider_npi": line.rendering_provider_npi,
            }
            if line.modifier:
                line_dict["modifier"] = line.modifier
            lines_data.append(line_dict)

        return {
            "member_id": edi_claim.member_id,
            "provider_npi": edi_claim.provider_npi,
            "claim_type": "professional",
            "service_date": service_date_val.isoformat() if hasattr(service_date_val, "isoformat") else str(service_date_val),
            "place_of_service": edi_claim.place_of_service,
            "primary_icd10": edi_claim.primary_icd10,
            "secondary_icd10": edi_claim.secondary_icd10,
            "tertiary_icd10": edi_claim.tertiary_icd10,
            "prior_auth_number": edi_claim.prior_auth_number,
            "referral_number": edi_claim.referral_number,
            "lines": lines_data,
        }

    @staticmethod
    def generate_sample_837() -> str:
        """Generate sample 837P EDI text for testing."""
        return """ISA*00*          *00*          *ZZ*SENDER         *ZZ*RECEIVER       *260301*1200*^*00501*000000001*0*P*:~GS*HC*SENDER*RECEIVER*20260301*1200*1*X*005010X222A1~ST*837*0001*005010X222A1~BHT*0019*00*123456789*20260301*1200*CH~NM1*41*2*SUBMITTER*TEST***46*1234567890~PER*IC* contact@test.com*TE*5551234567~NM1*40*2*RECEIVER*PAYER***46*9876543210~HL*1*20*1~NM1*85*2*PROVIDER*MEDICAL***XX*1111111111~N3*123 MAIN ST~N4*ANYTOWN*CA*90210~REF*0B*1111111111~HL*2*1*20~SBR*P*18*******CI~NM1*IL*1*DOE*JOHN****MI*MBR-001~N3*456 PATIENT LN~N4*CITY*CA*90211~DMG*D8*19850101*M~REF*1L*MBR-001~HL*3*2*1~PAT*19~NM1*QC*1*DOE*JOHN****MI*MBR-001~CLM*CLM001*250.00***11:1*Y*A*Y*Y~DTP*472*D8*20260215~REF*G1*PA12345~HI*ABK:E11.9*ABK:Z79.4~SV1*HC:99213*200*UN*1***1~DTP*472*D8*20260215~SE*24*0001~GE*1*1~IEA*1*000000001~"""


def parse(edi_text: str) -> ParseResult:
    """
    Convenience function to parse EDI 837P text.

    Args:
        edi_text: Raw EDI transaction set text.

    Returns:
        ParseResult with claims and metadata.
    """
    parser = EDI837Parser()
    return parser.parse(edi_text)


def generate_sample_837() -> str:
    """Generate sample 837P EDI text for testing."""
    return EDI837Parser.generate_sample_837()
