"""
NCCI (National Correct Coding Initiative) edit service for claims adjudication.
Validates claims against PTP (Procedure-to-Procedure) and MUE (Medically Unlikely Edit) rules.
Supports modifier bypass logic for -25, -59, -76, -XE, -XS, -XP, -XU.
"""

import logging
from dataclasses import dataclass

from src.models.claim import Claim, ClaimLine
from src.utils.ncci_edits import check_mue, check_ptp_edit, run_all_ncci_edits
from src.utils.rbrvs_rvu import RBRVS_TABLE, calculate_medicare_allowed

logger = logging.getLogger(__name__)

# Modifiers that may bypass PTP edits when modifier_indicator=1
PTP_BYPASS_MODIFIERS = {"25", "59", "76", "XE", "XS", "XP", "XU"}


@dataclass
class NCCIEditResult:
    """Result of NCCI edit validation for a claim."""

    violations: list[dict]
    adjusted_lines: list[dict]  # Line changes applied (line_number, action, details)
    recommended_actions: list[str]


def _normalize_modifier(mod: str | None) -> str | None:
    """Strip leading dash from modifier (e.g., '-25' -> '25')."""
    if not mod:
        return None
    return mod.lstrip("-").upper() if isinstance(mod, str) else None


def _has_ptp_bypass_modifier(modifier: str | None) -> bool:
    """Check if modifier allows PTP bypass."""
    norm = _normalize_modifier(modifier)
    return norm in PTP_BYPASS_MODIFIERS if norm else False


def _get_claim_line_data(claim: Claim) -> list[tuple[str, int, str | None]]:
    """Extract (cpt_code, quantity, modifier) from claim lines."""
    return [
        (line.cpt_code, line.quantity, line.modifier)
        for line in sorted(claim.lines, key=lambda l: l.line_number)
    ]


def _run_mue_checks(
    line_data: list[tuple[str, int, str | None]],
    lines_by_idx: list,
) -> tuple[list[dict], list[dict], list[str]]:
    """Run MUE edits; return (violations, adjusted_lines, recommended_actions)."""
    violations = []
    adjusted_lines = []
    recommended_actions = []
    for idx, (cpt, units, _) in enumerate(line_data):
        mue_result = check_mue(cpt, units)
        if mue_result:
            violations.append(mue_result)
            line_num = lines_by_idx[idx].line_number
            adjusted_lines.append(
                {
                    "line_number": line_num,
                    "action": "reduce_to_max",
                    "details": {
                        "cpt_code": cpt,
                        "billed_units": units,
                        "max_units": mue_result["max_units"],
                        "rationale": mue_result.get("rationale", ""),
                    },
                }
            )
            recommended_actions.append(
                f"Line {line_num}: Reduce {cpt} quantity from {units} to {mue_result['max_units']} (MUE)"
            )
    return violations, adjusted_lines, recommended_actions


def _run_ptp_checks(
    line_data: list[tuple[str, int, str | None]],
    lines_by_idx: list,
    use_modifier_bypass: bool,
) -> tuple[list[dict], list[dict], list[str]]:
    """Run PTP edits with modifier bypass; return (violations, adjusted_lines, recommended_actions)."""
    violations = []
    adjusted_lines = []
    recommended_actions = []
    for i in range(len(line_data)):
        for j in range(i + 1, len(line_data)):
            code1, _, mod1 = line_data[i]
            code2, _, mod2 = line_data[j]
            has_modifier = (
                _has_ptp_bypass_modifier(mod1) or _has_ptp_bypass_modifier(mod2)
                if use_modifier_bypass
                else False
            )
            ptp_result = check_ptp_edit(code1, code2, has_modifier=has_modifier)
            if ptp_result:
                _append_ptp_violation(
                    ptp_result, lines_by_idx[i], lines_by_idx[j],
                    violations, adjusted_lines, recommended_actions
                )
    return violations, adjusted_lines, recommended_actions


def _append_ptp_violation(
    ptp_result: dict,
    line_i: ClaimLine,
    line_j: ClaimLine,
    violations: list,
    adjusted_lines: list,
    recommended_actions: list,
) -> None:
    """Append a single PTP violation to the result lists."""
    violations.append(ptp_result)
    action = ptp_result.get("action", "deny_column2")
    col1, col2 = ptp_result.get("column1"), ptp_result.get("column2")
    deny_line = line_j if (line_i.cpt_code == col2 or line_j.cpt_code == col2) else line_i
    adjusted_lines.append(
        {
            "line_number": deny_line.line_number,
            "action": action,
            "details": {
                "column1": col1,
                "column2": col2,
                "rationale": ptp_result.get("rationale", ""),
                "modifier_allowed": ptp_result.get("modifier_allowed", False),
            },
        }
    )
    msg = (
        f"Line {deny_line.line_number}: Deny {col2} - bundled with {col1} (PTP)"
        if action == "deny_column2"
        else f"Line {deny_line.line_number}: Review {col2} - modifier may be required (PTP)"
    )
    recommended_actions.append(msg)


def validate_claim(
    claim: Claim,
    use_modifier_bypass: bool = True,
) -> NCCIEditResult:
    """
    Run NCCI PTP and MUE edits on a claim.
    Returns violations, suggested adjusted lines, and recommended actions.

    Args:
        claim: The claim to validate
        use_modifier_bypass: If True, -25/-59/-76/-XE/-XS/-XP/-XU allow PTP bypass where applicable

    Returns:
        NCCIEditResult with violations, adjusted lines, and recommended actions
    """
    violations = []
    adjusted_lines: list[dict] = []
    recommended_actions: list[str] = []

    if not claim.lines:
        logger.info("Claim %s has no lines; skipping NCCI edits", claim.id)
        return NCCIEditResult(
            violations=[],
            adjusted_lines=[],
            recommended_actions=[],
        )

    line_data = _get_claim_line_data(claim)
    lines_by_idx = sorted(claim.lines, key=lambda l: l.line_number)

    mue_violations, mue_adjusted, mue_actions = _run_mue_checks(line_data, lines_by_idx)
    violations.extend(mue_violations)
    adjusted_lines.extend(mue_adjusted)
    recommended_actions.extend(mue_actions)

    ptp_violations, ptp_adjusted, ptp_actions = _run_ptp_checks(
        line_data, lines_by_idx, use_modifier_bypass
    )
    violations.extend(ptp_violations)
    adjusted_lines.extend(ptp_adjusted)
    recommended_actions.extend(ptp_actions)

    if violations:
        logger.warning(
            "Claim %s: %d NCCI violations found",
            claim.id,
            len(violations),
            extra={"claim_id": claim.id, "violation_count": len(violations)},
        )
    else:
        logger.info("Claim %s: No NCCI violations", claim.id)

    return NCCIEditResult(
        violations=violations,
        adjusted_lines=adjusted_lines,
        recommended_actions=recommended_actions,
    )


def _apply_single_edit(claim: Claim, line_by_num: dict, adj: dict) -> None:
    """Apply a single NCCI edit adjustment to a claim line."""
    line_num = adj["line_number"]
    action = adj["action"]
    details = adj.get("details", {})

    line = line_by_num.get(line_num)
    if not line:
        logger.warning("Line %s not found on claim %s", line_num, claim.id)
        return

    if action == "reduce_to_max":
        max_units = details.get("max_units")
        if max_units is not None:
            old_qty = line.quantity
            line.quantity = max_units
            if old_qty > 0:
                factor = max_units / old_qty
                line.charge_amount = round(line.charge_amount * factor, 2)
                if line.allowed_amount:
                    line.allowed_amount = round(line.allowed_amount * factor, 2)
            logger.info("Claim %s line %s: reduced quantity from %s to %s (MUE)", claim.id, line_num, old_qty, max_units)
    elif action == "deny_column2":
        line.adjudication_status = "denied"
        line.denial_reason = details.get("rationale", "NCCI PTP edit: bundled procedure")
        logger.info("Claim %s line %s: denied (PTP)", claim.id, line_num)


def apply_edits(claim: Claim, result: NCCIEditResult) -> None:
    """
    Modify claim lines in place based on NCCIEditResult.
    Applies MUE reductions and PTP denials.

    Args:
        claim: The claim to modify (lines will be updated in place)
        result: NCCIEditResult from validate_claim()
    """
    line_by_num = {line.line_number: line for line in claim.lines}
    for adj in result.adjusted_lines:
        _apply_single_edit(claim, line_by_num, adj)

    claim.total_charge_amount = sum(line.charge_amount for line in claim.lines)
    claim.allowed_amount = sum(line.allowed_amount for line in claim.lines)
