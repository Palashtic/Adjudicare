from datetime import date
from src.models.claim import Claim, ClaimLine
from src.models.member import Member
from src.models.plan import Plan
from src.models.provider import Provider
from src.services.benefit_calculator import BenefitCalculator


def _make_claim(db_session, cpt="99213", charge=200.0, pos="11", icd="E11.9", claim_id="CALC-001"):
    claim = Claim(
        id=claim_id,
        member_id="TEST-MBR-001",
        provider_npi="1111111111",
        claim_type="professional",
        status="validated",
        service_date=date(2026, 6, 15),
        submission_date=date(2026, 6, 20),
        place_of_service=pos,
        primary_icd10=icd,
        total_charge_amount=charge,
        network_status="in_network",
    )
    claim.lines = [
        ClaimLine(claim_id=claim_id, line_number=1, cpt_code=cpt, charge_amount=charge)
    ]
    db_session.add(claim)
    db_session.flush()
    return claim


def test_basic_benefit_calculation(db_session):
    calc = BenefitCalculator(db_session)
    claim = _make_claim(db_session)
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()
    provider = db_session.query(Provider).filter(Provider.npi == "1111111111").first()

    result = calc.calculate(claim, member, plan, provider)

    assert result.allowed_amount > 0
    assert result.allowed_amount <= claim.total_charge_amount
    assert result.member_responsibility >= 0
    assert result.plan_paid >= 0
    assert abs(result.plan_paid + result.member_responsibility - result.allowed_amount) < 0.02


def test_preventive_covered_100_percent(db_session):
    calc = BenefitCalculator(db_session)
    claim = _make_claim(db_session, cpt="99386", icd="Z00.00", claim_id="CALC-PREV")
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()
    provider = db_session.query(Provider).filter(Provider.npi == "1111111111").first()

    result = calc.calculate(claim, member, plan, provider)

    assert result.is_preventive is True
    assert result.member_responsibility == 0.0
    assert result.plan_paid == result.allowed_amount


def test_copay_applied_for_pcp_visit(db_session):
    calc = BenefitCalculator(db_session)
    claim = _make_claim(db_session, claim_id="CALC-COPAY")
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()
    provider = db_session.query(Provider).filter(Provider.npi == "1111111111").first()

    result = calc.calculate(claim, member, plan, provider)

    assert result.copay == plan.in_network_copay_pcp


def test_deductible_applied(db_session):
    calc = BenefitCalculator(db_session)
    claim = _make_claim(db_session, charge=1000.0, claim_id="CALC-DED")
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()
    provider = db_session.query(Provider).filter(Provider.npi == "1111111111").first()

    result = calc.calculate(claim, member, plan, provider)

    # member should have deductible applied (deductible is $500)
    assert result.deductible_applied > 0
    assert result.member_responsibility > 0


def test_er_copay(db_session):
    calc = BenefitCalculator(db_session)
    claim = _make_claim(db_session, cpt="99283", charge=750.0, pos="23", claim_id="CALC-ER")
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()
    plan = db_session.query(Plan).filter(Plan.id == "TEST-PPO").first()
    provider = db_session.query(Provider).filter(Provider.npi == "1111111111").first()

    result = calc.calculate(claim, member, plan, provider)

    assert result.copay == plan.in_network_copay_er
