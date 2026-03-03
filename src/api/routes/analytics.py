"""Analytics API routes - executive dashboard, KPIs, financials, trends, denials."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _parse_dates(date_from: str | None, date_to: str | None) -> tuple[date, date]:
    """Parse optional date strings; default to last 30 days."""
    end = date.today()
    start = end - timedelta(days=30)
    if date_from:
        try:
            start = date.fromisoformat(date_from)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date_from format (use YYYY-MM-DD)")
    if date_to:
        try:
            end = date.fromisoformat(date_to)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date_to format (use YYYY-MM-DD)")
    if start > end:
        raise HTTPException(status_code=400, detail="date_from must be before date_to")
    return start, end


@router.get("/dashboard")
def get_dashboard(
    date_from: str | None = None,
    date_to: str | None = None,
    db: Session = Depends(get_db),
):
    """Executive dashboard with claim and financial metrics."""
    try:
        start, end = _parse_dates(date_from, date_to)
        svc = AnalyticsService(db)
        dashboard = svc.get_executive_dashboard(start, end)
        return {
            "date_from": str(start),
            "date_to": str(end),
            "total_claims": dashboard.total_claims,
            "approved": dashboard.approved,
            "denied": dashboard.denied,
            "pending": dashboard.pending,
            "total_charged": dashboard.total_charged,
            "total_allowed": dashboard.total_allowed,
            "total_paid": dashboard.total_paid,
            "total_member_responsibility": dashboard.total_member_responsibility,
            "savings_rate": dashboard.savings_rate,
            "mlr": dashboard.mlr,
            "avg_fraud_score": dashboard.avg_fraud_score,
            "pmpm": dashboard.pmpm,
            "claims_by_status": dashboard.claims_by_status,
            "claims_by_type": dashboard.claims_by_type,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/kpis")
def get_kpis(
    date_from: str | None = None,
    date_to: str | None = None,
    db: Session = Depends(get_db),
):
    """Operational KPIs."""
    try:
        start, end = _parse_dates(date_from, date_to)
        svc = AnalyticsService(db)
        kpis = svc.get_operational_kpis(start, end)
        return {
            "date_from": str(start),
            "date_to": str(end),
            "first_pass_rate": kpis.first_pass_rate,
            "avg_turnaround_hours": kpis.avg_turnaround_hours,
            "pend_rate": kpis.pend_rate,
            "denial_rate": kpis.denial_rate,
            "appeal_rate": kpis.appeal_rate,
            "overturn_rate": kpis.overturn_rate,
            "clean_claim_rate": kpis.clean_claim_rate,
            "avg_adjuster_handle_time": kpis.avg_adjuster_handle_time,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/financial")
def get_financial(
    date_from: str | None = None,
    date_to: str | None = None,
    db: Session = Depends(get_db),
):
    """Financial summary."""
    try:
        start, end = _parse_dates(date_from, date_to)
        svc = AnalyticsService(db)
        fin = svc.get_financial_summary(start, end)
        return {
            "date_from": str(start),
            "date_to": str(end),
            "total_charged": fin.total_charged,
            "total_allowed": fin.total_allowed,
            "total_paid": fin.total_paid,
            "network_discount": fin.network_discount,
            "member_deductibles": fin.member_deductibles,
            "member_copays": fin.member_copays,
            "member_coinsurance": fin.member_coinsurance,
            "member_total": fin.member_total,
            "plan_savings_pct": fin.plan_savings_pct,
            "top_cost_categories": fin.top_cost_categories,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trends")
def get_trends(
    period: str = "monthly",
    months_back: int = Query(12, ge=1, le=60),
    db: Session = Depends(get_db),
):
    """Claims trend data by period (daily, weekly, monthly)."""
    try:
        svc = AnalyticsService(db)
        trends = svc.get_claims_trend(period=period, months_back=months_back)
        return {
            "period": period,
            "months_back": months_back,
            "data": [
                {
                    "period": t.period,
                    "count": t.count,
                    "amount": t.amount,
                    "metric_value": t.metric_value,
                }
                for t in trends
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/denials")
def get_denials(db: Session = Depends(get_db)):
    """Denial analysis with provider and plan context."""
    try:
        svc = AnalyticsService(db)
        denials = svc.get_denial_analysis()
        return {
            "data": [
                {
                    "reason": d.reason,
                    "count": d.count,
                    "percentage": d.percentage,
                    "avg_amount": d.avg_amount,
                    "top_providers": d.top_providers,
                    "top_plans": d.top_plans,
                }
                for d in denials
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/providers/leaderboard")
def get_provider_leaderboard(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Provider leaderboard by claims and paid amount."""
    try:
        svc = AnalyticsService(db)
        rows = svc.get_provider_leaderboard(limit=limit)
        return {"data": rows}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/plans/comparison")
def get_plan_comparison(db: Session = Depends(get_db)):
    """Plan comparison by claims and cost."""
    try:
        svc = AnalyticsService(db)
        rows = svc.get_plan_comparison()
        return {"data": rows}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/utilization")
def get_utilization(db: Session = Depends(get_db)):
    """Utilization by service category."""
    try:
        svc = AnalyticsService(db)
        rows = svc.get_utilization_by_service_category()
        return {"data": rows}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
