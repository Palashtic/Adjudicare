"""
Comprehensive analytics and KPI engine for claims adjudication.
Provides executive dashboard, operational KPIs, financial summaries,
trends, denial analysis, and utilization reporting.
"""

import logging
from dataclasses import dataclass, field
from datetime import date, timedelta

from sqlalchemy import func, and_, or_
from sqlalchemy.orm import Session

from src.models.appeal import Appeal
from src.models.claim import Claim, ClaimLine
from src.models.member import Member
from src.models.plan import Plan
from src.models.provider import Provider
from src.utils.codes import SAMPLE_CPT_CODES

logger = logging.getLogger(__name__)


@dataclass
class ExecutiveDashboard:
    """Executive-level claim and financial metrics."""

    total_claims: int
    approved: int
    denied: int
    pending: int
    total_charged: float
    total_allowed: float
    total_paid: float
    total_member_responsibility: float
    savings_rate: float
    mlr: float  # medical loss ratio
    avg_fraud_score: float
    pmpm: float  # per member per month
    claims_by_status: dict[str, int] = field(default_factory=dict)
    claims_by_type: dict[str, int] = field(default_factory=dict)


@dataclass
class OperationalKPIs:
    """Operational performance indicators."""

    first_pass_rate: float
    avg_turnaround_hours: float
    pend_rate: float
    denial_rate: float
    appeal_rate: float
    overturn_rate: float
    clean_claim_rate: float
    avg_adjuster_handle_time: float


@dataclass
class FinancialSummary:
    """Financial breakdown and cost analysis."""

    total_charged: float
    total_allowed: float
    total_paid: float
    network_discount: float
    member_deductibles: float
    member_copays: float
    member_coinsurance: float
    member_total: float
    plan_savings_pct: float
    top_cost_categories: list[dict] = field(default_factory=list)


@dataclass
class TrendDataPoint:
    """Single data point for trend charts."""

    period: str
    count: int
    amount: float
    metric_value: float


@dataclass
class DenialAnalysis:
    """Denial reason breakdown with provider and plan context."""

    reason: str
    count: int
    percentage: float
    avg_amount: float
    top_providers: list[dict] = field(default_factory=list)
    top_plans: list[dict] = field(default_factory=list)


class AnalyticsService:
    """Comprehensive analytics and KPI engine."""

    def __init__(self, db: Session):
        self.db = db

    def get_executive_dashboard(
        self, date_from: date, date_to: date
    ) -> ExecutiveDashboard:
        """Aggregate executive-level metrics for the date range."""
        logger.info("Computing executive dashboard for %s to %s", date_from, date_to)

        base_filter = and_(
            Claim.service_date >= date_from,
            Claim.service_date <= date_to,
        )

        # Total counts by status
        status_counts = (
            self.db.query(Claim.status, func.count(Claim.id))
            .filter(base_filter)
            .group_by(Claim.status)
            .all()
        )
        claims_by_status = {row[0]: row[1] for row in status_counts}

        # Total counts by claim_type
        type_counts = (
            self.db.query(Claim.claim_type, func.count(Claim.id))
            .filter(base_filter)
            .group_by(Claim.claim_type)
            .all()
        )
        claims_by_type = {row[0]: row[1] for row in type_counts}

        # Aggregate amounts
        agg = (
            self.db.query(
                func.count(Claim.id).label("total"),
                func.coalesce(func.sum(Claim.total_charge_amount), 0).label("charged"),
                func.coalesce(func.sum(Claim.allowed_amount), 0).label("allowed"),
                func.coalesce(func.sum(Claim.paid_amount), 0).label("paid"),
                func.coalesce(func.sum(Claim.member_responsibility), 0).label("member_resp"),
                func.coalesce(func.avg(Claim.fraud_score), 0).label("avg_fraud"),
            )
            .filter(base_filter)
            .one()
        )

        total_claims = agg.total or 0
        total_charged = float(agg.charged or 0)
        total_allowed = float(agg.allowed or 0)
        total_paid = float(agg.paid or 0)
        total_member_responsibility = float(agg.member_resp or 0)
        avg_fraud_score = float(agg.avg_fraud or 0)

        approved = claims_by_status.get("approved", 0)
        denied = claims_by_status.get("denied", 0)
        pending = claims_by_status.get("pending", 0) + claims_by_status.get(
            "submitted", 0
        )

        # Savings rate: (charged - allowed) / charged
        savings_rate = (
            (total_charged - total_allowed) / total_charged
            if total_charged > 0
            else 0.0
        )

        # MLR: paid / premium equivalent (use allowed as proxy if premium unknown)
        mlr = total_paid / total_allowed if total_allowed > 0 else 0.0

        # PMPM: total_paid / (member_months)
        member_months = (
            self.db.query(
                func.count(func.distinct(Member.id)).label("members"),
            )
            .join(Claim, Claim.member_id == Member.id)
            .filter(base_filter)
            .scalar()
            or 1
        )
        months_in_range = max(1, (date_to - date_from).days / 30)
        pmpm = total_paid / (member_months * months_in_range) if member_months > 0 else 0.0

        return ExecutiveDashboard(
            total_claims=total_claims,
            approved=approved,
            denied=denied,
            pending=pending,
            total_charged=total_charged,
            total_allowed=total_allowed,
            total_paid=total_paid,
            total_member_responsibility=total_member_responsibility,
            savings_rate=savings_rate,
            mlr=mlr,
            avg_fraud_score=avg_fraud_score,
            pmpm=pmpm,
            claims_by_status=claims_by_status,
            claims_by_type=claims_by_type,
        )

    def get_operational_kpis(
        self, date_from: date, date_to: date
    ) -> OperationalKPIs:
        """Compute operational KPIs for adjudication performance."""
        logger.info("Computing operational KPIs for %s to %s", date_from, date_to)

        base_filter = and_(
            Claim.service_date >= date_from,
            Claim.service_date <= date_to,
        )

        total = (
            self.db.query(func.count(Claim.id)).filter(base_filter).scalar() or 0
        )
        if total == 0:
            return OperationalKPIs(
                first_pass_rate=0.0,
                avg_turnaround_hours=0.0,
                pend_rate=0.0,
                denial_rate=0.0,
                appeal_rate=0.0,
                overturn_rate=0.0,
                clean_claim_rate=0.0,
                avg_adjuster_handle_time=0.0,
            )

        # First-pass rate: approved without appeal / total adjudicated
        first_pass_approved = (
            self.db.query(func.count(Claim.id))
            .filter(base_filter, Claim.status == "approved")
            .scalar()
            or 0
        )
        appealed_claims = (
            self.db.query(func.count(func.distinct(Appeal.claim_id)))
            .filter(
                Appeal.filed_date >= date_from,
                Appeal.filed_date <= date_to,
            )
            .scalar()
            or 0
        )
        adjudicated = (
            self.db.query(func.count(Claim.id))
            .filter(base_filter, Claim.status.in_(["approved", "denied"]))
            .scalar()
            or 0
        )
        first_pass_rate = (
            (first_pass_approved - appealed_claims) / adjudicated
            if adjudicated > 0
            else 0.0
        )
        first_pass_rate = max(0.0, min(1.0, first_pass_rate))

        # Average turnaround hours (submission to adjudication)
        # SQLite: julianday gives fractional days; * 24 for hours
        turnaround = (
            self.db.query(
                func.avg(
                    (
                        func.julianday(Claim.adjudication_date)
                        - func.julianday(Claim.submission_date)
                    )
                    * 24
                )
            )
            .filter(
                base_filter,
                Claim.adjudication_date.isnot(None),
                Claim.submission_date.isnot(None),
            )
            .scalar()
        )
        avg_turnaround_hours = float(turnaround or 0.0)

        # Pend rate
        pending_count = (
            self.db.query(func.count(Claim.id))
            .filter(
                base_filter,
                or_(
                    Claim.status == "pending",
                    Claim.status == "submitted",
                ),
            )
            .scalar()
            or 0
        )
        pend_rate = pending_count / total if total > 0 else 0.0

        # Denial rate
        denied_count = (
            self.db.query(func.count(Claim.id))
            .filter(base_filter, Claim.status == "denied")
            .scalar()
            or 0
        )
        denial_rate = denied_count / total if total > 0 else 0.0

        # Appeal rate: appeals / denials
        appeal_rate = appealed_claims / denied_count if denied_count > 0 else 0.0

        # Overturn rate: overturned appeals / resolved appeals
        resolved_overturned = (
            self.db.query(func.count(Appeal.id))
            .filter(
                Appeal.filed_date >= date_from,
                Appeal.filed_date <= date_to,
                Appeal.resolution == "overturned",
            )
            .scalar()
            or 0
        )
        resolved_total = (
            self.db.query(func.count(Appeal.id))
            .filter(
                Appeal.filed_date >= date_from,
                Appeal.filed_date <= date_to,
                Appeal.resolution.in_(["overturned", "upheld", "partial"]),
            )
            .scalar()
            or 0
        )
        overturn_rate = (
            resolved_overturned / resolved_total if resolved_total > 0 else 0.0
        )

        # Clean claim rate: claims without denial_reason / total
        clean_count = (
            self.db.query(func.count(Claim.id))
            .filter(base_filter, Claim.denial_reason.is_(None))
            .scalar()
            or 0
        )
        clean_claim_rate = clean_count / total if total > 0 else 0.0

        # Avg adjuster handle time (proxy: adjudication - submission)
        avg_adjuster_handle_time = avg_turnaround_hours

        return OperationalKPIs(
            first_pass_rate=first_pass_rate,
            avg_turnaround_hours=avg_turnaround_hours,
            pend_rate=pend_rate,
            denial_rate=denial_rate,
            appeal_rate=appeal_rate,
            overturn_rate=overturn_rate,
            clean_claim_rate=clean_claim_rate,
            avg_adjuster_handle_time=avg_adjuster_handle_time,
        )

    def get_financial_summary(
        self, date_from: date, date_to: date
    ) -> FinancialSummary:
        """Financial breakdown and top cost categories."""
        logger.info("Computing financial summary for %s to %s", date_from, date_to)

        base_filter = and_(
            Claim.service_date >= date_from,
            Claim.service_date <= date_to,
        )

        agg = (
            self.db.query(
                func.coalesce(func.sum(Claim.total_charge_amount), 0).label("charged"),
                func.coalesce(func.sum(Claim.allowed_amount), 0).label("allowed"),
                func.coalesce(func.sum(Claim.paid_amount), 0).label("paid"),
                func.coalesce(func.sum(Claim.deductible_amount), 0).label("deduct"),
                func.coalesce(func.sum(Claim.copay_amount), 0).label("copay"),
                func.coalesce(func.sum(Claim.coinsurance_amount), 0).label("coin"),
            )
            .filter(base_filter)
            .one()
        )

        total_charged = float(agg.charged or 0)
        total_allowed = float(agg.allowed or 0)
        total_paid = float(agg.paid or 0)
        network_discount = total_charged - total_allowed
        member_deductibles = float(agg.deduct or 0)
        member_copays = float(agg.copay or 0)
        member_coinsurance = float(agg.coin or 0)
        member_total = member_deductibles + member_copays + member_coinsurance
        plan_savings_pct = (
            (total_charged - total_paid) / total_charged if total_charged > 0 else 0.0
        )

        # Top cost categories by claim_type
        cat_rows = (
            self.db.query(
                Claim.claim_type,
                func.count(Claim.id).label("cnt"),
                func.sum(Claim.paid_amount).label("amt"),
            )
            .filter(base_filter)
            .group_by(Claim.claim_type)
            .order_by(func.sum(Claim.paid_amount).desc())
            .limit(10)
            .all()
        )
        top_cost_categories = [
            {"category": r[0], "count": r[1], "amount": float(r[2] or 0)}
            for r in cat_rows
        ]

        return FinancialSummary(
            total_charged=total_charged,
            total_allowed=total_allowed,
            total_paid=total_paid,
            network_discount=network_discount,
            member_deductibles=member_deductibles,
            member_copays=member_copays,
            member_coinsurance=member_coinsurance,
            member_total=member_total,
            plan_savings_pct=plan_savings_pct,
            top_cost_categories=top_cost_categories,
        )

    def get_claims_trend(
        self,
        period: str = "monthly",
        months_back: int = 12,
    ) -> list[TrendDataPoint]:
        """Claims volume and amount trend by period (daily, weekly, monthly)."""
        logger.info("Computing claims trend: period=%s, months_back=%s", period, months_back)

        end_date = date.today()
        start_date = end_date - timedelta(days=months_back * 31)

        base_filter = and_(
            Claim.service_date >= start_date,
            Claim.service_date <= end_date,
        )

        # Use strftime for SQLite compatibility
        if period == "daily":
            trunc = func.strftime("%Y-%m-%d", Claim.service_date)
            fmt = "%Y-%m-%d"
        elif period == "weekly":
            trunc = func.strftime("%Y-%W", Claim.service_date)
            fmt = "%Y-%W"
        else:
            trunc = func.strftime("%Y-%m", Claim.service_date)
            fmt = "%Y-%m"

        rows = (
            self.db.query(
                trunc.label("period"),
                func.count(Claim.id).label("count"),
                func.coalesce(func.sum(Claim.paid_amount), 0).label("amount"),
            )
            .filter(base_filter)
            .group_by(trunc)
            .order_by(trunc)
            .all()
        )

        result = []
        for r in rows:
            period_str = str(r.period) if r.period else ""
            result.append(
                TrendDataPoint(
                    period=period_str,
                    count=r.count,
                    amount=float(r.amount or 0),
                    metric_value=float(r.amount or 0),
                )
            )
        return result

    def get_denial_analysis(self) -> list[DenialAnalysis]:
        """Breakdown of denial reasons with provider and plan context."""
        logger.info("Computing denial analysis")

        denied = (
            self.db.query(
                Claim.denial_reason,
                func.count(Claim.id).label("cnt"),
                func.avg(Claim.total_charge_amount).label("avg_amt"),
            )
            .filter(Claim.status == "denied", Claim.denial_reason.isnot(None))
            .group_by(Claim.denial_reason)
            .all()
        )

        result = []
        total_denied = sum(r.cnt for r in denied)

        for row in denied:
            reason = row.denial_reason or "Unknown"
            count = row.cnt
            pct = count / total_denied if total_denied > 0 else 0.0
            avg_amt = float(row.avg_amt or 0)

            # Top providers by denial count for this reason
            top_prov = (
                self.db.query(
                    Claim.provider_npi,
                    func.count(Claim.id).label("cnt"),
                )
                .filter(
                    Claim.status == "denied",
                    Claim.denial_reason == reason,
                )
                .group_by(Claim.provider_npi)
                .order_by(func.count(Claim.id).desc())
                .limit(5)
                .all()
            )
            top_providers = [{"npi": p[0], "count": p[1]} for p in top_prov]

            # Top plans by denial count
            top_plan_rows = (
                self.db.query(Member.plan_id, func.count(Claim.id).label("cnt"))
                .join(Claim, Claim.member_id == Member.id)
                .filter(
                    Claim.status == "denied",
                    Claim.denial_reason == reason,
                )
                .group_by(Member.plan_id)
                .order_by(func.count(Claim.id).desc())
                .limit(5)
                .all()
            )
            top_plans = [{"plan_id": p[0], "count": p[1]} for p in top_plan_rows]

            result.append(
                DenialAnalysis(
                    reason=reason,
                    count=count,
                    percentage=pct,
                    avg_amount=avg_amt,
                    top_providers=top_providers,
                    top_plans=top_plans,
                )
            )

        return result

    def get_provider_leaderboard(self, limit: int = 20) -> list[dict]:
        """Provider performance by claim volume and paid amount."""
        logger.info("Computing provider leaderboard, limit=%s", limit)

        rows = (
            self.db.query(
                Claim.provider_npi,
                Provider.organization_name,
                Provider.specialty,
                func.count(Claim.id).label("claims"),
                func.coalesce(func.sum(Claim.paid_amount), 0).label("paid"),
                func.avg(Claim.fraud_score).label("avg_fraud"),
            )
            .join(Provider, Provider.npi == Claim.provider_npi)
            .filter(Claim.status == "approved")
            .group_by(Claim.provider_npi, Provider.organization_name, Provider.specialty)
            .order_by(func.sum(Claim.paid_amount).desc())
            .limit(limit)
            .all()
        )

        return [
            {
                "npi": r[0],
                "organization_name": r[1],
                "specialty": r[2],
                "claims_count": r[3],
                "total_paid": float(r[4] or 0),
                "avg_fraud_score": float(r[5] or 0),
            }
            for r in rows
        ]

    def get_plan_comparison(self) -> list[dict]:
        """Plan-level claim and cost comparison."""
        logger.info("Computing plan comparison")

        rows = (
            self.db.query(
                Plan.id,
                Plan.name,
                Plan.plan_type,
                func.count(Claim.id).label("claims"),
                func.coalesce(func.sum(Claim.paid_amount), 0).label("paid"),
                func.count(func.distinct(Claim.member_id)).label("members"),
            )
            .join(Member, Member.plan_id == Plan.id)
            .join(Claim, Claim.member_id == Member.id)
            .filter(Claim.status == "approved")
            .group_by(Plan.id, Plan.name, Plan.plan_type)
            .all()
        )

        result = []
        for r in rows:
            members = r[5] or 1
            result.append(
                {
                    "plan_id": r[0],
                    "plan_name": r[1],
                    "plan_type": r[2],
                    "claims_count": r[3],
                    "total_paid": float(r[4] or 0),
                    "member_count": members,
                    "pmpm": float(r[4] or 0) / members if members > 0 else 0,
                }
            )
        return result

    def get_utilization_by_service_category(self) -> list[dict]:
        """Claims and spend by service category (from CPT mapping)."""
        logger.info("Computing utilization by service category")

        lines = (
            self.db.query(
                ClaimLine.cpt_code,
                func.count(ClaimLine.id).label("lines"),
                func.coalesce(func.sum(ClaimLine.paid_amount), 0).label("paid"),
            )
            .join(Claim, Claim.id == ClaimLine.claim_id)
            .filter(Claim.status == "approved")
            .group_by(ClaimLine.cpt_code)
            .all()
        )

        category_agg: dict[str, dict] = {}
        for row in lines:
            cpt = row.cpt_code
            info = SAMPLE_CPT_CODES.get(cpt, {})
            category = info.get("category", "Other")
            if category not in category_agg:
                category_agg[category] = {"lines": 0, "paid": 0.0}
            category_agg[category]["lines"] += row.lines
            category_agg[category]["paid"] += float(row.paid or 0)

        return [
            {
                "category": cat,
                "line_count": data["lines"],
                "total_paid": data["paid"],
            }
            for cat, data in sorted(
                category_agg.items(),
                key=lambda x: x[1]["paid"],
                reverse=True,
            )
        ]
