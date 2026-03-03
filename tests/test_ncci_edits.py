"""Tests for NCCI edit validation."""

from src.utils.ncci_edits import check_ptp_edit, check_mue, run_all_ncci_edits


def test_ptp_edit_detection():
    """99214+99213 should be caught as PTP edit (mutually exclusive E&M levels)."""
    result = check_ptp_edit("99214", "99213", has_modifier=False)
    assert result is not None
    assert result["violation"] is True
    assert "99214" in (result["column1"], result["column2"])
    assert "99213" in (result["column1"], result["column2"])
    assert "E&M" in result["rationale"] or "Mutually" in result["rationale"]


def test_mue_violation():
    """Billing 5 units of 99213 should fail MUE (max 1 unit per day)."""
    result = check_mue("99213", 5)
    assert result is not None
    assert result["violation"] is True
    assert result["cpt_code"] == "99213"
    assert result["billed_units"] == 5
    assert result["max_units"] == 1
    assert result["action"] == "reduce_to_max"


def test_no_violations_clean_claim():
    """Single valid line and non-overlapping codes should pass all edits."""
    codes = [
        ("99214", 1, None),
        ("80053", 1, None),
    ]
    violations = run_all_ncci_edits(codes)
    assert len(violations) == 0


def test_modifier_bypass():
    """-59 modifier should allow otherwise-violating pair (e.g. 10060+99213)."""
    # Without modifier: 10060+99213 violates (I&D includes E&M unless modifier)
    result_no_mod = check_ptp_edit("10060", "99213", has_modifier=False)
    assert result_no_mod is not None
    assert result_no_mod["violation"] is True
    assert result_no_mod["modifier_allowed"] is True

    # With -59 modifier: should pass (modifier_indicator=1 allows modifier bypass)
    result_with_mod = check_ptp_edit("10060", "99213", has_modifier=True)
    assert result_with_mod is None

    # run_all_ncci_edits with -59 on one line should return no PTP violation for this pair
    codes_with_59 = [
        ("10060", 1, "59"),
        ("99213", 1, None),
    ]
    violations = run_all_ncci_edits(codes_with_59)
    ptp_violations = [v for v in violations if "column1" in v or "column2" in v]
    assert len(ptp_violations) == 0
