"""Tests for analytics API endpoints."""


def test_dashboard_endpoint(client):
    """Dashboard endpoint should return 200 and expected keys."""
    response = client.get("/api/v1/analytics/dashboard")
    assert response.status_code == 200
    data = response.json()
    assert "total_claims" in data
    assert "approved" in data
    assert "denied" in data
    assert "pending" in data
    assert "total_charged" in data
    assert "total_allowed" in data
    assert "total_paid" in data
    assert "date_from" in data
    assert "date_to" in data


def test_kpis_endpoint(client):
    """KPIs endpoint should return 200."""
    response = client.get("/api/v1/analytics/kpis")
    assert response.status_code == 200
    data = response.json()
    assert "first_pass_rate" in data
    assert "avg_turnaround_hours" in data
    assert "denial_rate" in data
    assert "date_from" in data


def test_financial_endpoint(client):
    """Financial endpoint should return 200."""
    response = client.get("/api/v1/analytics/financial")
    assert response.status_code == 200
    data = response.json()
    assert "total_charged" in data
    assert "total_allowed" in data
    assert "total_paid" in data
    assert "member_total" in data
    assert "top_cost_categories" in data


def test_denials_endpoint(client):
    """Denials endpoint should return 200."""
    response = client.get("/api/v1/analytics/denials")
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert isinstance(data["data"], list)
