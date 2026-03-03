from datetime import date
from src.services.eligibility_service import EligibilityService


def test_eligible_member(db_session):
    service = EligibilityService(db_session)
    result = service.check_eligibility("TEST-MBR-001", date(2026, 6, 15))
    assert result.is_eligible is True
    assert result.plan_id == "TEST-PPO"
    assert result.reason is None


def test_terminated_member(db_session):
    service = EligibilityService(db_session)
    result = service.check_eligibility("TEST-MBR-TERM", date(2026, 3, 1))
    assert result.is_eligible is False
    assert "not active" in result.reason.lower() or "termination" in result.reason.lower()


def test_member_not_found(db_session):
    service = EligibilityService(db_session)
    result = service.check_eligibility("NONEXISTENT", date(2026, 6, 15))
    assert result.is_eligible is False
    assert "not found" in result.reason.lower()


def test_service_before_effective_date(db_session):
    service = EligibilityService(db_session)
    result = service.check_eligibility("TEST-MBR-001", date(2025, 6, 15))
    assert result.is_eligible is False
    assert "before" in result.reason.lower()


def test_get_or_create_accumulator(db_session):
    service = EligibilityService(db_session)
    acc = service.get_or_create_accumulator(
        "TEST-MBR-001", 2026, "deductible", "in_network", 500.0
    )
    assert acc is not None
    assert acc.limit_amount == 500.0
    assert acc.accumulated_amount == 0.0


def test_update_accumulator(db_session):
    service = EligibilityService(db_session)
    acc = service.get_or_create_accumulator(
        "TEST-MBR-001", 2026, "deductible", "in_network", 500.0
    )
    service.update_accumulator(acc, 200.0)
    assert acc.accumulated_amount == 200.0
    assert acc.remaining == 300.0
    assert acc.is_met is False

    service.update_accumulator(acc, 400.0)
    assert acc.accumulated_amount == 500.0
    assert acc.is_met is True
