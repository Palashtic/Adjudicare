from datetime import date
from src.models.claim import Claim, ClaimLine
from src.models.member import Member
from src.services.fraud_detector import FraudDetector


def _make_claim(db_session, charge=200.0, cpt="99213", icd="E11.9", claim_id="FRAUD-001"):
    claim = Claim(
        id=claim_id,
        member_id="TEST-MBR-001",
        provider_npi="1111111111",
        claim_type="professional",
        status="validated",
        service_date=date(2026, 6, 15),
        submission_date=date(2026, 6, 20),
        place_of_service="11",
        primary_icd10=icd,
        total_charge_amount=charge,
    )
    claim.lines = [
        ClaimLine(claim_id=claim_id, line_number=1, cpt_code=cpt, charge_amount=charge)
    ]
    db_session.add(claim)
    db_session.flush()
    return claim


def test_normal_claim_low_fraud_score(db_session):
    detector = FraudDetector(db_session)
    claim = _make_claim(db_session)
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()

    score, flags = detector.score_claim(claim, member)

    assert 0.0 <= score <= 1.0
    assert score < 0.75  # should not trigger fraud threshold


def test_high_cost_claim_flagged(db_session):
    detector = FraudDetector(db_session)
    claim = _make_claim(db_session, charge=50000.0, claim_id="FRAUD-HIGH")
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()

    score, flags = detector.score_claim(claim, member)

    assert "HIGH_COST" in flags


def test_upcoding_detection(db_session):
    detector = FraudDetector(db_session)
    # high-complexity E&M with simple diagnosis
    claim = _make_claim(
        db_session, cpt="99215", charge=300.0, icd="J06.9", claim_id="FRAUD-UPCODE"
    )
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()

    score, flags = detector.score_claim(claim, member)

    assert "POTENTIAL_UPCODING" in flags


def test_excessive_line_charge_flagged(db_session):
    detector = FraudDetector(db_session)
    # CPT 99213 avg cost is $130, charging $500
    claim = _make_claim(db_session, charge=500.0, cpt="99213", claim_id="FRAUD-EXCESS")
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()

    score, flags = detector.score_claim(claim, member)

    assert "EXCESSIVE_LINE_CHARGE" in flags


def test_feature_extraction(db_session):
    detector = FraudDetector(db_session)
    claim = _make_claim(db_session, claim_id="FRAUD-FEAT")
    member = db_session.query(Member).filter(Member.id == "TEST-MBR-001").first()

    features = detector._extract_features(claim, member)

    assert len(features) == 7
    assert features[0] == claim.total_charge_amount  # total charge
    assert features[1] == 1.0  # num lines
