"""
ML-based provider profiling and tiering service.
Builds composite scores from claim metrics and assigns gold/silver/bronze/watch tiers.
"""

import logging
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import Session
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from src.models.claim import Claim, ClaimLine
from src.models.provider import Provider

logger = logging.getLogger(__name__)


@dataclass
class ProviderProfile:
    """Profile of a provider with claim metrics and tier."""

    npi: str
    name: str
    specialty: str
    total_claims: int
    total_charged: float
    total_allowed: float
    avg_charge: float
    denial_rate: float
    fraud_score: float
    clean_claim_rate: float
    avg_turnaround_days: float
    peer_percentile: float
    tier: str  # gold, silver, bronze, watch
    composite_score: float


@dataclass
class PeerComparison:
    """Comparison of a provider metric vs peer distribution."""

    provider_npi: str
    specialty: str
    metric_name: str
    provider_value: float
    peer_avg: float
    peer_median: float
    peer_p25: float
    peer_p75: float
    percentile_rank: float


@dataclass
class ProviderCluster:
    """Result of KMeans clustering on providers."""

    cluster_id: int
    label: str
    provider_count: int
    avg_claims: float
    avg_cost: float
    avg_denial_rate: float
    avg_fraud_score: float
    providers: list[str]


class ProviderProfiler:
    """
    ML-based provider profiling: features, tiering, clustering, peer comparison.
    """

    def __init__(self, db: Session):
        self.db = db

    def profile_provider(self, npi: str) -> ProviderProfile | None:
        """Build a full profile for a single provider by NPI."""
        provider = self.db.query(Provider).filter(Provider.npi == npi).first()
        if not provider:
            logger.warning("Provider NPI %s not found", npi)
            return None

        name = self._provider_name(provider)
        specialty = provider.specialty or "Unknown"

        # Aggregate claim metrics
        claim_stats = (
            self.db.query(
                func.count(Claim.id).label("total_claims"),
                func.coalesce(func.sum(Claim.total_charge_amount), 0).label("total_charged"),
                func.coalesce(func.sum(Claim.allowed_amount), 0).label("total_allowed"),
                func.coalesce(func.avg(Claim.fraud_score), 0).label("avg_fraud"),
            )
            .filter(Claim.provider_npi == npi)
            .first()
        )

        if not claim_stats or claim_stats.total_claims == 0:
            return self._empty_profile(npi, name, specialty)

        total_claims = claim_stats.total_claims or 0
        total_charged = float(claim_stats.total_charged or 0)
        total_allowed = float(claim_stats.total_allowed or 0)
        avg_charge = total_charged / total_claims if total_claims else 0.0
        fraud_score = float(claim_stats.avg_fraud or 0) or float(provider.fraud_score or 0)

        denied_count = (
            self.db.query(func.count(Claim.id))
            .filter(Claim.provider_npi == npi, Claim.denial_reason.isnot(None))
            .scalar()
            or 0
        )
        denial_rate = denied_count / total_claims if total_claims else 0.0
        clean_claim_rate = 1.0 - denial_rate

        # Turnaround days: adjudication_date - submission_date
        turnarounds = (
            self.db.query(
                func.julianday(Claim.adjudication_date) - func.julianday(Claim.submission_date)
            )
            .filter(
                Claim.provider_npi == npi,
                Claim.adjudication_date.isnot(None),
            )
            .all()
        )
        avg_turnaround_days = float(np.mean([t[0] for t in turnarounds if t[0] is not None] or [0]))

        # Code diversity: unique CPT codes from claim lines
        cpt_subq = (
            self.db.query(ClaimLine.cpt_code)
            .join(Claim)
            .filter(Claim.provider_npi == npi)
            .distinct()
        )
        code_diversity = self.db.query(func.count()).select_from(cpt_subq.subquery()).scalar() or 0

        # Unique members
        unique_members = (
            self.db.query(func.count(func.distinct(Claim.member_id)))
            .filter(Claim.provider_npi == npi)
            .scalar()
            or 0
        )

        features = {
            "total_claims": total_claims,
            "avg_charge": avg_charge,
            "denial_rate": denial_rate,
            "fraud_score": fraud_score,
            "unique_members": unique_members,
            "code_diversity": code_diversity,
        }
        composite_score = self._compute_composite(features)
        peer_percentile = self._peer_percentile(npi, specialty, composite_score)
        tier = self._assign_tier_from_percentile(peer_percentile)

        return ProviderProfile(
            npi=npi,
            name=name,
            specialty=specialty,
            total_claims=total_claims,
            total_charged=total_charged,
            total_allowed=total_allowed,
            avg_charge=avg_charge,
            denial_rate=denial_rate,
            fraud_score=fraud_score,
            clean_claim_rate=clean_claim_rate,
            avg_turnaround_days=avg_turnaround_days,
            peer_percentile=peer_percentile,
            tier=tier,
            composite_score=composite_score,
        )

    def get_all_profiles(self, specialty: str | None = None) -> list[ProviderProfile]:
        """Return profiles for all providers, optionally filtered by specialty."""
        q = self.db.query(Provider.npi).filter(Provider.is_active == True)
        if specialty:
            q = q.filter(Provider.specialty == specialty)
        npis = [r[0] for r in q.all()]
        profiles = []
        for npi in npis:
            p = self.profile_provider(npi)
            if p:
                profiles.append(p)
        return profiles

    def tier_providers(self) -> list[ProviderProfile]:
        """
        Assign gold/silver/bronze/watch based on composite score percentiles.
        Top 20%=gold, next 30%=silver, next 30%=bronze, bottom 20%=watch.
        """
        profiles = self.get_all_profiles()
        if not profiles:
            return []
        return self._assign_tiers(profiles)

    def compare_to_peers(self, npi: str) -> list[PeerComparison]:
        """Compare a provider's metrics to peers in the same specialty."""
        profile = self.profile_provider(npi)
        if not profile:
            return []

        specialty = profile.specialty or "Unknown"
        comparisons = []

        metrics = [
            ("total_claims", profile.total_claims, "Count"),
            ("avg_charge", profile.avg_charge, "Amount"),
            ("denial_rate", profile.denial_rate, "Rate"),
            ("fraud_score", profile.fraud_score, "Score"),
            ("clean_claim_rate", profile.clean_claim_rate, "Rate"),
        ]

        peer_profiles = [p for p in self.get_all_profiles(specialty=specialty) if p.npi != npi]
        if not peer_profiles:
            peer_profiles = self.get_all_profiles()

        df = pd.DataFrame(
            [
                {
                    "total_claims": p.total_claims,
                    "avg_charge": p.avg_charge,
                    "denial_rate": p.denial_rate,
                    "fraud_score": p.fraud_score,
                    "clean_claim_rate": p.clean_claim_rate,
                }
                for p in peer_profiles
            ]
        )
        if df.empty:
            return comparisons

        for key, val, _ in metrics:
            s = df[key]
            peer_avg = float(s.mean())
            peer_median = float(s.median())
            peer_p25 = float(s.quantile(0.25))
            peer_p75 = float(s.quantile(0.75))
            percentile_rank = float((s < val).sum() / len(s) * 100) if len(s) > 0 else 50.0

            comparisons.append(
                PeerComparison(
                    provider_npi=npi,
                    specialty=specialty,
                    metric_name=key,
                    provider_value=val,
                    peer_avg=peer_avg,
                    peer_median=peer_median,
                    peer_p25=peer_p25,
                    peer_p75=peer_p75,
                    percentile_rank=percentile_rank,
                )
            )
        return comparisons

    def cluster_providers(self, n_clusters: int = 4) -> list[ProviderCluster]:
        """Cluster providers using KMeans on claim features."""
        profiles = self.get_all_profiles()
        if len(profiles) < n_clusters:
            logger.warning("Fewer providers than clusters; reducing n_clusters")
            n_clusters = min(len(profiles), 2) or 1

        df = pd.DataFrame(
            [
                {
                    "npi": p.npi,
                    "total_claims": p.total_claims,
                    "avg_charge": p.avg_charge,
                    "denial_rate": p.denial_rate,
                    "fraud_score": p.fraud_score,
                    "unique_members": self._unique_members_for(p.npi),
                    "code_diversity": self._code_diversity_for(p.npi),
                }
                for p in profiles
            ]
        )
        if df.empty:
            return []

        feature_cols = ["total_claims", "avg_charge", "denial_rate", "fraud_score", "code_diversity"]
        X = df[feature_cols].fillna(0)
        scaler = StandardScaler()
        x_scaled = scaler.fit_transform(X)

        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = kmeans.fit_predict(x_scaled)
        df["cluster"] = labels

        clusters = []
        labels_map = {i: f"cluster_{i}" for i in range(n_clusters)}
        for cid in range(n_clusters):
            sub = df[df["cluster"] == cid]
            clusters.append(
                ProviderCluster(
                    cluster_id=cid,
                    label=labels_map[cid],
                    provider_count=len(sub),
                    avg_claims=float(sub["total_claims"].mean()),
                    avg_cost=float(sub["avg_charge"].mean()),
                    avg_denial_rate=float(sub["denial_rate"].mean()),
                    avg_fraud_score=float(sub["fraud_score"].mean()),
                    providers=list(sub["npi"].values),
                )
            )
        logger.info("Clustered %d providers into %d clusters", len(profiles), n_clusters)
        return clusters

    def get_outlier_providers(self, std_threshold: float = 2.0) -> list[ProviderProfile]:
        """Identify providers whose composite score is > std_threshold std devs from mean."""
        profiles = self.get_all_profiles()
        if not profiles:
            return []

        scores = np.array([p.composite_score for p in profiles])
        mean_score = float(np.mean(scores))
        std_score = float(np.std(scores)) or 1e-6

        outliers = [
            p
            for p in profiles
            if abs(p.composite_score - mean_score) > std_threshold * std_score
        ]
        logger.info("Found %d outlier providers (threshold=%.1f)", len(outliers), std_threshold)
        return outliers

    def update_provider_stats(self) -> int:
        """Batch update all provider average_claim_amount, total_claims_count, fraud_score."""
        providers = self.db.query(Provider).all()
        updated = 0
        for p in providers:
            row = (
                self.db.query(
                    func.count(Claim.id).label("total_claims"),
                    func.avg(Claim.total_charge_amount).label("avg_charge"),
                    func.avg(Claim.fraud_score).label("avg_fraud"),
                )
                .filter(Claim.provider_npi == p.npi)
                .first()
            )
            if row and row.total_claims:
                p.total_claims_count = row.total_claims
                p.average_claim_amount = float(row.avg_charge or 0)
                p.fraud_score = float(row.avg_fraud or 0)
                updated += 1
        self.db.commit()
        logger.info("Updated stats for %d providers", updated)
        return updated

    def _provider_name(self, p: Provider) -> str:
        if p.organization_name:
            return p.organization_name
        parts = [p.first_name or "", p.last_name or ""]
        return " ".join(parts).strip() or p.npi

    def _empty_profile(self, npi: str, name: str, specialty: str) -> ProviderProfile:
        return ProviderProfile(
            npi=npi,
            name=name,
            specialty=specialty,
            total_claims=0,
            total_charged=0.0,
            total_allowed=0.0,
            avg_charge=0.0,
            denial_rate=0.0,
            fraud_score=0.0,
            clean_claim_rate=1.0,
            avg_turnaround_days=0.0,
            peer_percentile=50.0,
            tier="bronze",
            composite_score=0.0,
        )

    def _compute_composite(
        self,
        features: dict,
    ) -> float:
        """Build composite score: higher = better. Favor low denial, low fraud, high volume."""
        total_claims = features.get("total_claims", 0)
        avg_charge = features.get("avg_charge", 0)
        denial_rate = features.get("denial_rate", 0)
        fraud_score = features.get("fraud_score", 0)
        unique_members = features.get("unique_members", 0)
        code_diversity = features.get("code_diversity", 0)

        # Normalize components (rough scales)
        vol_score = min(1.0, total_claims / 100) if total_claims else 0
        charge_score = min(1.0, avg_charge / 500) if avg_charge else 0
        clean_score = 1.0 - denial_rate
        fraud_penalty = min(1.0, fraud_score / 0.5)
        member_score = min(1.0, unique_members / 50) if unique_members else 0
        diversity_score = min(1.0, code_diversity / 30) if code_diversity else 0

        composite = (
            0.25 * vol_score
            + 0.15 * charge_score
            + 0.30 * clean_score
            + 0.20 * (1 - fraud_penalty)
            + 0.05 * member_score
            + 0.05 * diversity_score
        )
        return round(composite, 4)

    def _peer_percentile(self, _npi: str, specialty: str, composite_score: float) -> float:
        all_in_specialty = self.get_all_profiles(specialty=specialty)
        if not all_in_specialty:
            return 50.0
        scores = [p.composite_score for p in all_in_specialty]
        rank = sum(1 for s in scores if s < composite_score) / len(scores) * 100
        return round(rank, 2)

    def _assign_tier_from_percentile(self, percentile: float) -> str:
        if percentile >= 80:
            return "gold"
        if percentile >= 50:
            return "silver"
        if percentile >= 20:
            return "bronze"
        return "watch"

    def _assign_tiers(self, profiles: list[ProviderProfile]) -> list[ProviderProfile]:
        scores = [p.composite_score for p in profiles]
        n = len(scores)
        sorted_idx = np.argsort(scores)[::-1]
        for i, idx in enumerate(sorted_idx):
            pct = (n - i) / n * 100 if n else 0
            if pct >= 80:
                tier = "gold"
            elif pct >= 50:
                tier = "silver"
            elif pct >= 20:
                tier = "bronze"
            else:
                tier = "watch"
            profiles[idx] = ProviderProfile(
                npi=profiles[idx].npi,
                name=profiles[idx].name,
                specialty=profiles[idx].specialty,
                total_claims=profiles[idx].total_claims,
                total_charged=profiles[idx].total_charged,
                total_allowed=profiles[idx].total_allowed,
                avg_charge=profiles[idx].avg_charge,
                denial_rate=profiles[idx].denial_rate,
                fraud_score=profiles[idx].fraud_score,
                clean_claim_rate=profiles[idx].clean_claim_rate,
                avg_turnaround_days=profiles[idx].avg_turnaround_days,
                peer_percentile=profiles[idx].peer_percentile,
                tier=tier,
                composite_score=profiles[idx].composite_score,
            )
        return profiles

    def _unique_members_for(self, npi: str) -> int:
        r = (
            self.db.query(func.count(func.distinct(Claim.member_id)))
            .filter(Claim.provider_npi == npi)
            .scalar()
        )
        return r or 0

    def _code_diversity_for(self, npi: str) -> int:
        subq = (
            self.db.query(ClaimLine.cpt_code)
            .join(Claim)
            .filter(Claim.provider_npi == npi)
            .distinct()
        )
        return self.db.query(func.count()).select_from(subq.subquery()).scalar() or 0
