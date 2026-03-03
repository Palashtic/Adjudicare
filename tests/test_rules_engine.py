from datetime import date, timedelta
from src.models.claim import Claim, ClaimLine
from src.models.member import Member
from src.models.plan import Plan
from src.services.rules_engine import RulesEngine


def _make_claim(db_session, **overrides):
    defaults = dict(
        id="TEST-CLM-001",
        member_id="TEST-MBR-001",
        provider_npi="1111111111",
        claim_type="professional",
        status="submitted",
        service_date=date(2026, 6, 15),
        submission_date=date(2026, 6, 20),
        place_of_service="11",
        primary_icd10="E11.9",
        total_charge_amount=200.0,
    )
    defaults.update(overrides)
    claim = Claim(**defaults)
    claim.lines = [
        ClaimLine(
            claim_id=defaults["id"],
            line_number=1,
            cpt_code="99213",
            charge_amount=200.0,
        )
    ]
    db_session.add(claim)
    db_session.flush()
    return claim


def test_all_rules_pass(db_session):
    engine = RulesEngine(db_session)
    claim = _make_claim(db_session)
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()

    results = engine.run_all_rules(claim, member, plan)
    assert all(r.passed for r in results)


def test_timely_filing_failure(db_session):
    engine = RulesEngine(db_session)
    claim = _make_claim(
        db_session,
        id="TEST-CLM-TF",
        service_date=date(2024, 1, 1),
        submission_date=date(2026, 6, 20),
    )
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()

    results = engine.run_all_rules(claim, member, plan)
    assert not results[0].passed
    assert "timely filing" in results[0].reason.lower()


def test_invalid_icd10(db_session):
    engine = RulesEngine(db_session)
    claim = _make_claim(db_session, id="TEST-CLM-ICD", primary_icd10="INVALID")
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()

    results = engine.run_all_rules(claim, member, plan)
    failed = [r for r in results if not r.passed]
    assert len(failed) > 0


def test_invalid_provider(db_session):
    engine = RulesEngine(db_session)
    claim = _make_claim(db_session, id="TEST-CLM-PROV", provider_npi="0000000000")
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()

    results = engine.run_all_rules(claim, member, plan)
    failed = [r for r in results if not r.passed]
    assert len(failed) > 0
    assert "provider" in failed[0].reason.lower()


def test_duplicate_detection(db_session):
    engine = RulesEngine(db_session)
    _make_claim(db_session, id="TEST-CLM-ORIG", status="approved")

    dup_claim = _make_claim(db_session, id="TEST-CLM-DUP")

    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()

    results = engine.run_all_rules(dup_claim, member, plan)
    failed = [r for r in results if not r.passed]
    assert any("duplicate" in r.reason.lower() for r in failed)


def test_network_status_determination(db_session):
    engine = RulesEngine(db_session)
    from src.models.provider import Provider

    in_net = db_session.query(Provider).filter(Provider.npi == "1111111111").first()
    assert engine.determine_network_status(in_net) == "in_network"

    oon = db_session.query(Provider).filter(Provider.npi == "2222222222").first()
    assert engine.determine_network_status(oon) == "out_of_network"

    assert engine.determine_network_status(None) == "out_of_network"
