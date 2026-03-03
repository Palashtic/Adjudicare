"""
HCC risk adjustment and member risk scoring service.
Uses ICD-10 to HCC mapping for risk scores and care gap identification.
"""

import logging
from dataclasses import dataclass

import numpy as np
from sqlalchemy.orm import Session

from src.models.claim import Claim
from src.models.member import Member, MemberAccumulator

logger = logging.getLogger(__name__)

# ICD-10 prefix -> (HCC code, description, coefficient)
# Coefficients approximate CMS-HCC model relative weights
HCC_MAP: dict[str, tuple[str, str, float]] = {
    "E11": ("HCC19", "Diabetes with chronic complications", 0.302),
    "E10": ("HCC18", "Diabetes without chronic complications", 0.189),
    "I50": ("HCC85", "Congestive heart failure", 0.331),
    "I25": ("HCC96", "Chronic coronary artery disease", 0.267),
    "I10": ("HCC108", "Hypertension", 0.132),
    "J44": ("HCC111", "Chronic obstructive pulmonary disease", 0.382),
    "G30": ("HCC51", "Alzheimer's disease and related disorders", 0.331),
    "N18": ("HCC136", "Chronic kidney disease", 0.369),
    "C34": ("HCC9", "Lung and other respiratory cancers", 0.457),
    "C50": ("HCC11", "Breast cancer", 0.334),
    "C61": ("HCC12", "Prostate cancer", 0.291),
    "C19": ("HCC10", "Colorectal cancer", 0.378),
    "M05": ("HCC40", "Rheumatoid arthritis", 0.312),
    "F32": ("HCC59", "Major depressive disorder", 0.271),
    "F33": ("HCC60", "Depression with bipolar", 0.302),
    "K21": ("HCC34", "GERD and reflux", 0.142),
    "K50": ("HCC35", "Inflammatory bowel disease", 0.332),
    "G40": ("HCC79", "Epilepsy and seizures", 0.289),
    "M81": ("HCC109", "Osteoporosis", 0.218),
    "J45": ("HCC112", "Asthma", 0.198),
}


@dataclass
class MemberRiskProfile:
    """Risk profile for a member including HCC risk score and utilization."""

    member_id: str
    name: str
    age: int
    gender: str
    risk_score: float
    hcc_categories: list[dict]  # {code, description, coefficient}
    predicted_annual_cost: float
    risk_tier: str  # low, moderate, high, very_high
    care_gaps: list[str]
    chronic_conditions: list[str]
    utilization_summary: dict


@dataclass
class PopulationRiskSummary:
    """Summary of risk across the member population."""

    total_members: int
    avg_risk_score: float
    risk_distribution: dict[str, int]  # tier -> count
    total_predicted_cost: float
    high_risk_members: list[str]
    care_gap_prevalence: dict[str, int]


class RiskStratifier:
    """
    HCC risk adjustment and member risk scoring.
    Scores members from claims ICD-10 and identifies care gaps.
    """

    def __init__(self, db: Session):
        self.db = db

    def score_member(self, member_id: str) -> MemberRiskProfile | None:
        """Compute HCC risk score and full risk profile for a member."""
        member = self.db.query(Member).filter(Member.id == member_id).first()
        if not member:
            logger.warning("Member %s not found", member_id)
            return None

        name = f"{member.first_name or ''} {member.last_name or ''}".strip() or member_id
        age = member.age
        gender = member.gender or "U"

        # Collect all ICD-10 codes from claims
        icd_codes = self._get_member_icd_codes(member_id)
        hcc_categories = self._map_icd_to_hcc(icd_codes)
        risk_score = sum(hcc["coefficient"] for hcc in hcc_categories)
        if risk_score < 0.5:
            risk_score = 0.5  # Minimum floor

        chronic_conditions = list(dict.fromkeys(h["description"] for h in hcc_categories))

        predicted_cost = self.predict_annual_cost(member_id, hcc_categories, risk_score)
        risk_tier = self._risk_tier_from_score(risk_score)
        care_gaps = self.identify_care_gaps(member_id)
        utilization_summary = self._utilization_summary(member_id)

        return MemberRiskProfile(
            member_id=member_id,
            name=name,
            age=age,
            gender=gender,
            risk_score=round(risk_score, 4),
            hcc_categories=hcc_categories,
            predicted_annual_cost=predicted_cost,
            risk_tier=risk_tier,
            care_gaps=care_gaps,
            chronic_conditions=chronic_conditions,
            utilization_summary=utilization_summary,
        )

    def score_population(self) -> PopulationRiskSummary:
        """Compute population-level risk summary."""
        members = self.db.query(Member).filter(Member.is_active == True).all()
        member_ids = [m.id for m in members]

        profiles: list[MemberRiskProfile] = []
        for mid in member_ids:
            p = self.score_member(mid)
            if p:
                profiles.append(p)

        if not profiles:
            return PopulationRiskSummary(
                total_members=0,
                avg_risk_score=0.0,
                risk_distribution={"low": 0, "moderate": 0, "high": 0, "very_high": 0},
                total_predicted_cost=0.0,
                high_risk_members=[],
                care_gap_prevalence={},
            )

        risk_distribution: dict[str, int] = {}
        for t in ("low", "moderate", "high", "very_high"):
            risk_distribution[t] = sum(1 for p in profiles if p.risk_tier == t)

        care_gap_prevalence: dict[str, int] = {}
        for p in profiles:
            for gap in p.care_gaps:
                care_gap_prevalence[gap] = care_gap_prevalence.get(gap, 0) + 1

        high_risk = self.get_high_risk_members(threshold=2.0)

        return PopulationRiskSummary(
            total_members=len(profiles),
            avg_risk_score=round(float(np.mean([p.risk_score for p in profiles])), 4),
            risk_distribution=risk_distribution,
            total_predicted_cost=round(sum(p.predicted_annual_cost for p in profiles), 2),
            high_risk_members=high_risk,
            care_gap_prevalence=care_gap_prevalence,
        )

    def identify_care_gaps(self, member_id: str) -> list[str]:
        """Identify missing preventive services based on age and gender."""
        member = self.db.query(Member).filter(Member.id == member_id).first()
        if not member:
            return []

        gaps: list[str] = []
        age = member.age
        gender = (member.gender or "").upper()

        # Age-based gaps
        if age >= 50:
            if not self._has_preventive(
                member_id, ["G0121", "G0122", "45378", "45380", "45384", "45385"]
            ):
                gaps.append("Colorectal cancer screening (age 50+)")
        if age >= 65:
            if not self._has_preventive(member_id, ["G0297", "G0298", "G0299", "G0300"]):
                gaps.append("Lung cancer screening (age 65+)")
        if age >= 65:
            if not self._has_preventive(member_id, ["G0268", "G0293"]):
                gaps.append("Annual wellness visit (age 65+)")

        # Gender-based gaps
        if gender == "F":
            if age >= 21 and age < 65:
                if not self._has_preventive(
                    member_id, ["77065", "77066", "77067", "G0202"]
                ):
                    gaps.append("Cervical cancer screening")
            if age >= 40:
                if not self._has_preventive(
                    member_id, ["77063", "77065", "77066", "77067", "G0202", "G0234"]
                ):
                    gaps.append("Mammography screening (age 40+)")

        # Universal
        if age >= 18 and not self._has_any_office_visit(member_id):
            gaps.append("Annual preventive visit")

        return gaps

    def get_high_risk_members(self, threshold: float = 2.0) -> list[str]:
        """Return member IDs with risk score >= threshold."""
        members = self.db.query(Member).filter(Member.is_active == True).all()
        high_risk: list[str] = []
        for m in members:
            p = self.score_member(m.id)
            if p and p.risk_score >= threshold:
                high_risk.append(m.id)
        logger.info("Identified %d high-risk members (threshold=%.1f)", len(high_risk), threshold)
        return high_risk

    def predict_annual_cost(
        self,
        member_id: str,
        hcc_categories: list[dict] | None = None,
        risk_score: float | None = None,
    ) -> float:
        """Predict annual cost from historical claims and risk score."""
        claims = self.db.query(Claim).filter(Claim.member_id == member_id).all()
        if not claims:
            risk = risk_score
            if risk is None and hcc_categories is not None:
                risk = max(0.5, sum(h["coefficient"] for h in hcc_categories))
            if risk is None:
                icd_codes = self._get_member_icd_codes(member_id)
                hcc_cats = self._map_icd_to_hcc(icd_codes)
                risk = max(0.5, sum(h["coefficient"] for h in hcc_cats)) if hcc_cats else 1.0
            return round(risk * 5000, 2)  # Base $5k per risk point

        # Use paid amounts, annualize if partial year
        total_paid = sum(c.paid_amount or c.allowed_amount or 0 for c in claims)
        if len(claims) >= 10:
            return round(total_paid, 2)
        months = len(set(getattr(c.service_date, "month", 1) for c in claims)) or 1
        factor = 12.0 / max(1, months)
        return round(total_paid * factor, 2)

    def _get_member_icd_codes(self, member_id: str) -> list[str]:
        """Collect all ICD-10 codes from member claims."""
        claims = self.db.query(Claim).filter(Claim.member_id == member_id).all()
        codes: list[str] = []
        for c in claims:
            for icd in [c.primary_icd10, c.secondary_icd10, c.tertiary_icd10]:
                if icd:
                    codes.append(icd[:3])  # Use 3-char prefix for HCC mapping
        return list(dict.fromkeys(codes))

    def _map_icd_to_hcc(self, icd_codes: list[str]) -> list[dict]:
        """Map ICD-10 codes to HCC categories with coefficients."""
        seen_hcc: set[str] = set()
        result: list[dict] = []
        for code in icd_codes:
            prefix = code[:3] if len(code) >= 3 else code
            if prefix in HCC_MAP and prefix not in seen_hcc:
                hcc_code, desc, coef = HCC_MAP[prefix]
                seen_hcc.add(prefix)
                result.append(
                    {"code": hcc_code, "description": desc, "coefficient": coef}
                )
        return result

    def _risk_tier_from_score(self, score: float) -> str:
        """<1.0=low, 1.0-2.0=moderate, 2.0-4.0=high, >4.0=very_high"""
        if score < 1.0:
            return "low"
        if score < 2.0:
            return "moderate"
        if score <= 4.0:
            return "high"
        return "very_high"

    def _utilization_summary(self, member_id: str) -> dict:
        """Summarize claim utilization for the member."""
        claims = self.db.query(Claim).filter(Claim.member_id == member_id).all()
        total_charged = sum(c.total_charge_amount or 0 for c in claims)
        total_paid = sum(c.paid_amount or c.allowed_amount or 0 for c in claims)
        claim_count = len(claims)
        inpatient = sum(1 for c in claims if (c.place_of_service or "") == "21")
        outpatient = sum(1 for c in claims if (c.place_of_service or "") in ("11", "22"))
        er = sum(1 for c in claims if (c.place_of_service or "") == "23")
        return {
            "total_claims": claim_count,
            "total_charged": round(total_charged, 2),
            "total_paid": round(total_paid, 2),
            "inpatient_visits": inpatient,
            "outpatient_visits": outpatient,
            "er_visits": er,
        }

    def _has_preventive(self, member_id: str, cpt_codes: list[str]) -> bool:
        """Check if member has claims for any of the given CPT codes."""
        from src.models.claim import ClaimLine

        found = (
            self.db.query(ClaimLine.id)
            .join(Claim)
            .filter(Claim.member_id == member_id, ClaimLine.cpt_code.in_(cpt_codes))
            .first()
        )
        return found is not None

    def _has_any_office_visit(self, member_id: str) -> bool:
        """Check if member had any office visit."""
        office_cpts = [
            "99202", "99203", "99204", "99212", "99213", "99214", "99215", "99201"
        ]
        return self._has_preventive(member_id, office_cpts)
