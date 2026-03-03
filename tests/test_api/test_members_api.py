def test_get_member(client):
    response = client.get("/api/v1/members/TEST-MBR-001")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "TEST-MBR-001"
    assert data["first_name"] == "Jane"
    assert data["is_active"] is True
    assert "accumulators" in data
    assert "age" in data


def test_get_member_not_found(client):
    response = client.get("/api/v1/members/NONEXISTENT")
    assert response.status_code == 404


def test_check_eligibility(client):
    response = client.get(
        "/api/v1/members/TEST-MBR-001/eligibility",
        params={"service_date": "2026-06-15"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_eligible"] is True
    assert data["plan_id"] == "TEST-PPO"


def test_check_eligibility_terminated(client):
    response = client.get(
        "/api/v1/members/TEST-MBR-TERM/eligibility",
        params={"service_date": "2026-06-15"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_eligible"] is False


def test_list_members(client):
    response = client.get("/api/v1/members/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2


def test_create_member(client):
    response = client.post("/api/v1/members/", json={
        "id": "NEW-MBR-001",
        "first_name": "New",
        "last_name": "Member",
        "date_of_birth": "1995-03-20",
        "gender": "M",
        "plan_id": "TEST-PPO",
        "effective_date": "2026-01-01",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == "NEW-MBR-001"
