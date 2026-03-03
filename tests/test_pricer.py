"""Tests for pricing (RBRVS and DRG)."""

from src.utils.rbrvs_rvu import calculate_medicare_allowed
from src.utils.drg_weights import calculate_drg_payment


def test_rbrvs_pricing():
    """99214 should return a value based on RVUs * conversion factor."""
    result = calculate_medicare_allowed("99214", is_facility=False)
    assert result is not None
    assert result["cpt_code"] == "99214"
    assert result["medicare_allowed"] > 0
    assert result["conversion_factor"] == 32.74
    # 99214: total_rvu_nonfacility ~4.72, so allowed ~4.72 * 32.74
    expected_approx = result["total_rvu"] * 32.74
    assert abs(result["medicare_allowed"] - expected_approx) < 1.0


def test_drg_pricing():
    """DRG 470 should calculate correctly."""
    result = calculate_drg_payment("470")
    assert "error" not in result
    assert result["drg_code"] == "470"
    assert result["drg_weight"] == 1.7388
    assert result["drg_payment"] > 0
    assert result["total_payment"] > 0
    # base_rate * labor_share * wage_index + nonlabor ~ 6544.83 * 1.7388
    assert result["total_payment"] > 10000


def test_medicare_allowed_with_modifier():
    """Modifier 52 (reduced services 50%) should reduce allowed amount."""
    result_full = calculate_medicare_allowed("99214", modifier=None)
    result_half = calculate_medicare_allowed("99214", modifier="52")
    assert result_full is not None
    assert result_half is not None
    assert result_half["modifier_factor"] == 0.5
    # Modifier 52 applies 50% to RVU-based calc; allow for rounding
    assert abs(result_half["medicare_allowed"] - result_full["medicare_allowed"] * 0.5) < 0.01
