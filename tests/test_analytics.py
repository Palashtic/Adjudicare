"""Tests for analytics service."""

from datetime import date

from src.services.analytics_service import AnalyticsService
from src.services.claims_processor import ClaimsProcessor
from src.schemas.claim import ClaimCreate, ClaimLineCreate


SERVICE_DATE = date(2026, 2, 15)


def test_executive_dashboard_empty(db_session):
    """No claims in range; dashboard should return zeros."""
    svc = AnalyticsService(db_session)
    dashboard = svc.get_executive_dashboard(SERVICE_DATE, SERVICE_DATE)

    assert dashboard.total_claims == 0
    assert dashboard.approved == 0
    assert dashboard.denied == 0
    assert dashboard.pending == 0
    assert dashboard.total_charged == 0.0
    assert dashboard.total_allowed == 0.0
    assert dashboard.total_paid == 0.0
    assert dashboard.total_member_responsibility == 0.0
    assert dashboard.savings_rate == 0.0
    assert dashboard.mlr == 0.0
    assert dashboard.avg_fraud_score == 0.0
    assert dashboard.pmpm == 0.0


def test_dashboard_with_claims(db_session):
    """Submit claims via ClaimsProcessor, then check dashboard has non-zero values."""
    processor = ClaimsProcessor(db_session)
    claim_data = ClaimCreate(
        member_id="TEST-MBR-001",
        provider_npi="1111111111",
        claim_type="professional",
        service_date=SERVICE_DATE,
        place_of_service="11",
        primary_icd10="E11.9",
        lines=[
            ClaimLineCreate(cpt_code="99214", charge_amount=250.0),
            ClaimLineCreate(cpt_code="80053", charge_amount=75.0),
        ],
    )
    result = processor.submit_and_process(claim_data)
    db_session.commit()

    assert result.status == "approved"
    assert result.total_charges == 325.0

    svc = AnalyticsService(db_session)
    dashboard = svc.get_executive_dashboard(SERVICE_DATE, SERVICE_DATE)

    assert dashboard.total_claims >= 1
    assert dashboard.approved >= 1
    assert dashboard.total_charged >= 325.0
    assert dashboard.total_allowed > 0
    # total_paid or total_member_responsibility should reflect the claim (member may pay via deductible)
    assert (dashboard.total_paid + dashboard.total_member_responsibility) > 0
