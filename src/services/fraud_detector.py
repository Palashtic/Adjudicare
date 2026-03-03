"""
ML-based fraud detection service.
Uses an ensemble of heuristic rules and a trained scikit-learn model
to score claims for anomalous patterns.
"""

import logging
from datetime import timedelta

import numpy as np
from sqlalchemy.orm import Session
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from src.models.claim import Claim
from src.models.member import Member
from src.models.provider import Provider
from src.utils.codes import HIGH_COST_THRESHOLD, SAMPLE_CPT_CODES

logger = logging.getLogger(__name__)


class FraudSignal:
    def __init__(self, flag: str, weight: float, description: str):
        self.flag = flag
        self.weight = weight
        self.description = description


class FraudDetector:
    def __init__(self, db: Session):
        self.db = db
        self._model: IsolationForest | None = None
        self._scaler: StandardScaler | None = None

    def score_claim(self, claim: Claim, member: Member) -> tuple[float, list[str]]:
        signals = []
        signals.extend(self._check_high_cost(claim))
        signals.extend(self._check_frequency(claim, member))
        signals.extend(self._check_provider_patterns(claim))
        signals.extend(self._check_upcoding(claim))
        signals.extend(self._check_unbundling(claim))
        signals.extend(self._check_phantom_billing(claim, member))

        heuristic_score = self._aggregate_heuristic_score(signals)

        ml_score = self._ml_anomaly_score(claim, member)

        # weighted blend: 60% heuristic, 40% ML
        final_score = round(0.6 * heuristic_score + 0.4 * ml_score, 4)
        final_score = min(1.0, max(0.0, final_score))

        flags = [s.flag for s in signals]
        if flags:
            logger.warning(
                "Claim %s fraud score: %.4f | flags: %s",
                claim.id, final_score, ", ".join(flags),
            )

        return final_score, flags

    def _check_high_cost(self, claim: Claim) -> list[FraudSignal]:
        signals = []
        if claim.total_charge_amount > HIGH_COST_THRESHOLD:
            signals.append(FraudSignal(
                "HIGH_COST",
                0.3,
                f"Charge ${claim.total_charge_amount:,.2f} exceeds threshold ${HIGH_COST_THRESHOLD:,.2f}",
            ))

        for line in claim.lines:
            cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
            if cpt_info and line.charge_amount > cpt_info["avg_cost"] * 3:
                signals.append(FraudSignal(
                    "EXCESSIVE_LINE_CHARGE",
                    0.4,
                    f"Line {line.line_number} charges ${line.charge_amount:.2f} "
                    f"vs avg ${cpt_info['avg_cost']:.2f} for CPT {line.cpt_code}",
                ))
        return signals

    def _check_frequency(self, claim: Claim, member: Member) -> list[FraudSignal]:
        signals = []
        window_start = claim.service_date - timedelta(days=30)
        recent_claims = (
            self.db.query(Claim)
            .filter(
                Claim.member_id == member.id,
                Claim.service_date >= window_start,
                Claim.service_date <= claim.service_date,
                Claim.id != claim.id,
            )
            .count()
        )
        if recent_claims > 10:
            signals.append(FraudSignal(
                "HIGH_FREQUENCY",
                0.5,
                f"Member has {recent_claims} claims in the past 30 days",
            ))
        elif recent_claims > 5:
            signals.append(FraudSignal(
                "ELEVATED_FREQUENCY",
                0.2,
                f"Member has {recent_claims} claims in the past 30 days",
            ))

        same_day_claims = (
            self.db.query(Claim)
            .filter(
                Claim.member_id == member.id,
                Claim.service_date == claim.service_date,
                Claim.id != claim.id,
            )
            .count()
        )
        if same_day_claims >= 3:
            signals.append(FraudSignal(
                "SAME_DAY_MULTIPLE",
                0.4,
                f"Member has {same_day_claims + 1} claims on {claim.service_date}",
            ))

        return signals

    def _check_provider_patterns(self, claim: Claim) -> list[FraudSignal]:
        signals = []
        provider = self.db.query(Provider).filter(Provider.npi == claim.provider_npi).first()
        if not provider:
            return signals

        if provider.fraud_score > 0.5:
            signals.append(FraudSignal(
                "HIGH_RISK_PROVIDER",
                0.5,
                f"Provider {provider.npi} has elevated fraud score {provider.fraud_score:.2f}",
            ))

        if provider.total_claims_count > 100 and provider.average_claim_amount > 0:
            ratio = claim.total_charge_amount / provider.average_claim_amount
            if ratio > 5:
                signals.append(FraudSignal(
                    "PROVIDER_CHARGE_OUTLIER",
                    0.3,
                    f"Charge is {ratio:.1f}x provider's average",
                ))

        return signals

    def _check_upcoding(self, claim: Claim) -> list[FraudSignal]:
        """Detect potential upcoding: billing higher-level E&M codes than warranted."""
        signals = []
        high_level_em = {"99215", "99205", "99285"}
        for line in claim.lines:
            if line.cpt_code in high_level_em:
                icd_codes = [claim.primary_icd10]
                simple_conditions = {"J06.9", "J02.9", "L70.0", "B34.9", "R50.9"}
                if any(icd in simple_conditions for icd in icd_codes):
                    signals.append(FraudSignal(
                        "POTENTIAL_UPCODING",
                        0.6,
                        f"High-complexity E&M code {line.cpt_code} with simple diagnosis",
                    ))
        return signals

    def _check_unbundling(self, claim: Claim) -> list[FraudSignal]:
        """Detect unbundling: billing separate codes that should be bundled."""
        signals = []
        cpt_codes = {line.cpt_code for line in claim.lines}

        bundled_pairs = [
            ({"36415", "80053"}, "Venipuncture should be bundled with lab panel"),
            ({"99213", "99214"}, "Multiple E&M codes on same visit"),
            ({"99214", "99215"}, "Multiple E&M codes on same visit"),
        ]

        for pair, description in bundled_pairs:
            if pair.issubset(cpt_codes):
                signals.append(FraudSignal(
                    "UNBUNDLING",
                    0.4,
                    description,
                ))
        return signals

    def _check_phantom_billing(self, claim: Claim, member: Member) -> list[FraudSignal]:
        """Detect services unlikely for patient demographics."""
        signals = []
        age = member.age
        pediatric_codes = set()  # would contain pediatric-specific CPTs
        geriatric_codes = set()  # would contain geriatric-specific CPTs

        # age-based anomaly: knee replacement on a child
        surgical_codes = {"27447", "29881"}
        claim_cpts = {line.cpt_code for line in claim.lines}
        if claim_cpts & surgical_codes and age < 18:
            signals.append(FraudSignal(
                "AGE_MISMATCH",
                0.7,
                f"Surgical procedure billed for {age}-year-old member",
            ))

        return signals

    def _aggregate_heuristic_score(self, signals: list[FraudSignal]) -> float:
        if not signals:
            return 0.0
        total_weight = sum(s.weight for s in signals)
        return min(1.0, total_weight / max(len(signals), 1))

    def _ml_anomaly_score(self, claim: Claim, member: Member) -> float:
        """
        Run an Isolation Forest anomaly detection model on claim features.
        Returns a score between 0 (normal) and 1 (anomalous).
        """
        features = self._extract_features(claim, member)
        feature_array = np.array([features])

        if self._model is None:
            self._model = IsolationForest(
                n_estimators=100,
                contamination=0.05,
                random_state=42,
            )
            historical_features = self._get_historical_features(limit=500)
            if len(historical_features) >= 10:
                self._scaler = StandardScaler()
                scaled = self._scaler.fit_transform(historical_features)
                self._model.fit(scaled)
            else:
                # not enough data to train; return neutral score
                return 0.3

        if self._scaler:
            feature_array = self._scaler.transform(feature_array)

        raw_score = self._model.decision_function(feature_array)[0]
        # isolation forest: lower = more anomalous; normalize to 0-1
        normalized = max(0.0, min(1.0, 0.5 - raw_score))
        return round(normalized, 4)

    def _extract_features(self, claim: Claim, member: Member) -> list[float]:
        num_lines = len(claim.lines)
        max_line_charge = max((l.charge_amount for l in claim.lines), default=0)
        avg_line_charge = claim.total_charge_amount / max(num_lines, 1)
        is_er = 1.0 if claim.place_of_service == "23" else 0.0
        member_age = float(member.age)
        has_secondary_dx = 1.0 if claim.secondary_icd10 else 0.0

        return [
            claim.total_charge_amount,
            float(num_lines),
            max_line_charge,
            avg_line_charge,
            is_er,
            member_age,
            has_secondary_dx,
        ]

    def _get_historical_features(self, limit: int = 500) -> np.ndarray:
        claims = (
            self.db.query(Claim)
            .filter(Claim.status != "submitted")
            .order_by(Claim.created_at.desc())
            .limit(limit)
            .all()
        )
        if not claims:
            return np.array([])

        features = []
        for c in claims:
            member = self.db.query(Member).filter(Member.id == c.member_id).first()
            if member:
                features.append(self._extract_features(c, member))
        return np.array(features) if features else np.array([])
