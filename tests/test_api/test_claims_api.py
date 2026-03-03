from datetime import date


def test_submit_and_adjudicate_claim(client):
    response = client.post("/api/v1/claims/", json={
        "member_id": "TEST-MBR-001",
        "provider_npi": "1111111111",
        "claim_type": "professional",
        "service_date": "2026-06-15",
        "place_of_service": "11",
        "primary_icd10": "E11.9",
        "lines": [
            {"cpt_code": "99213", "charge_amount": 200.0},
        ],
    })
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "approved"
    assert data["claim_id"].startswith("CLM-")
    assert data["eob_id"] is not None


def test_submit_claim_only(client):
    response = client.post("/api/v1/claims/submit", json={
        "member_id": "TEST-MBR-001",
        "provider_npi": "1111111111",
        "claim_type": "professional",
        "service_date": "2026-06-15",
        "place_of_service": "11",
        "primary_icd10": "I10",
        "lines": [
            {"cpt_code": "99214", "charge_amount": 250.0},
        ],
    })
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "submitted"


def test_get_claim_not_found(client):
    response = client.get("/api/v1/claims/NONEXISTENT")
    assert response.status_code == 404


def test_list_claims(client):
    # submit a claim first
    client.post("/api/v1/claims/", json={
        "member_id": "TEST-MBR-001",
        "provider_npi": "1111111111",
        "claim_type": "professional",
        "service_date": "2026-06-15",
        "primary_icd10": "E11.9",
        "lines": [{"cpt_code": "99213", "charge_amount": 200.0}],
    })

    response = client.get("/api/v1/claims/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_claims_summary(client):
    client.post("/api/v1/claims/", json={
        "member_id": "TEST-MBR-001",
        "provider_npi": "1111111111",
        "claim_type": "professional",
        "service_date": "2026-06-15",
        "primary_icd10": "E11.9",
        "lines": [{"cpt_code": "99213", "charge_amount": 200.0}],
    })

    response = client.get("/api/v1/claims/stats/summary")
    assert response.status_code == 200
    data = response.json()
    assert "total_claims" in data
    assert "total_paid" in data
    assert "savings_rate" in data


def test_denied_claim_response(client):
    response = client.post("/api/v1/claims/", json={
        "member_id": "TEST-MBR-TERM",
        "provider_npi": "1111111111",
        "claim_type": "professional",
        "service_date": "2026-06-15",
        "primary_icd10": "E11.9",
        "lines": [{"cpt_code": "99213", "charge_amount": 200.0}],
    })
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "denied"
    assert data["denial_reason"] is not None
