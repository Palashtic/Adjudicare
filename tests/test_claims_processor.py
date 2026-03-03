from datetime import date
from src.schemas.claim import ClaimCreate, ClaimLineCreate
from src.services.claims_processor import ClaimsProcessor


def _standard_claim_data():
    return ClaimCreate(
        member_id="TEST-MBR-001",
        provider_npi="1111111111",
        claim_type="professional",
        service_date=date(2026, 6, 15),
        place_of_service="11",
        primary_icd10="E11.9",
        lines=[
            ClaimLineCreate(cpt_code="99213", charge_amount=200.0),
        ],
    )


def test_end_to_end_claim_approval(db_session):
    processor = ClaimsProcessor(db_session)
    claim_data = _standard_claim_data()

    result = processor.submit_and_process(claim_data)

    assert result.claim_id is not None
    assert result.status == "approved"
    assert result.action == "pay"
    assert result.total_charges == 200.0
    assert result.allowed_amount > 0
    assert result.plan_paid >= 0
    assert result.member_responsibility >= 0
    assert result.eob_id is not None


def test_ineligible_member_denied(db_session):
    processor = ClaimsProcessor(db_session)
    claim_data = ClaimCreate(
        member_id="TEST-MBR-TERM",
        provider_npi="1111111111",
        claim_type="professional",
        service_date=date(2026, 3, 1),
        place_of_service="11",
        primary_icd10="E11.9",
        lines=[ClaimLineCreate(cpt_code="99213", charge_amount=200.0)],
    )

    result = processor.submit_and_process(claim_data)

    assert result.status == "denied"
    assert result.action == "deny"
    assert result.plan_paid == 0.0


def test_nonexistent_member_denied(db_session):
    processor = ClaimsProcessor(db_session)
    claim_data = ClaimCreate(
        member_id="DOES-NOT-EXIST",
        provider_npi="1111111111",
        claim_type="professional",
        service_date=date(2026, 6, 15),
        place_of_service="11",
        primary_icd10="E11.9",
        lines=[ClaimLineCreate(cpt_code="99213", charge_amount=200.0)],
    )

    result = processor.submit_and_process(claim_data)

    assert result.status == "denied"


def test_invalid_provider_denied(db_session):
    processor = ClaimsProcessor(db_session)
    claim_data = ClaimCreate(
        member_id="TEST-MBR-001",
        provider_npi="0000000000",
        claim_type="professional",
        service_date=date(2026, 6, 15),
        place_of_service="11",
        primary_icd10="E11.9",
        lines=[ClaimLineCreate(cpt_code="99213", charge_amount=200.0)],
    )

    result = processor.submit_and_process(claim_data)

    assert result.status == "denied"
    assert "provider" in result.denial_reason.lower()


def test_preventive_claim_no_member_cost(db_session):
    processor = ClaimsProcessor(db_session)
    claim_data = ClaimCreate(
        member_id="TEST-MBR-001",
        provider_npi="1111111111",
        claim_type="professional",
        service_date=date(2026, 6, 15),
        place_of_service="11",
        primary_icd10="Z00.00",
        lines=[ClaimLineCreate(cpt_code="99386", charge_amount=350.0)],
    )

    result = processor.submit_and_process(claim_data)

    assert result.status == "approved"
    assert result.member_responsibility == 0.0
    assert result.plan_paid > 0


def test_multi_line_claim(db_session):
    processor = ClaimsProcessor(db_session)
    claim_data = ClaimCreate(
        member_id="TEST-MBR-001",
        provider_npi="1111111111",
        claim_type="professional",
        service_date=date(2026, 6, 15),
        place_of_service="11",
        primary_icd10="E11.9",
        lines=[
            ClaimLineCreate(cpt_code="99214", charge_amount=250.0),
            ClaimLineCreate(cpt_code="80053", charge_amount=75.0),
            ClaimLineCreate(cpt_code="85025", charge_amount=50.0),
        ],
    )

    result = processor.submit_and_process(claim_data)

    assert result.status == "approved"
    assert result.total_charges == 375.0


def test_processing_notes_populated(db_session):
    processor = ClaimsProcessor(db_session)
    claim_data = _standard_claim_data()

    result = processor.submit_and_process(claim_data)

    assert len(result.processing_notes) > 0
    assert any("eligible" in n.lower() or "eligibility" in n.lower() for n in result.processing_notes)
