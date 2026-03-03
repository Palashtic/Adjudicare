"""
Coordination of Benefits (COB) engine for claims adjudication.
Determines primary/secondary/tertiary payer responsibility using standard COB rules:
- Birthday rule
- Gender rule
- Active/inactive employee rule
- Dependent child order
- Medicare secondary payer
"""

from dataclasses import dataclass
from datetime import date
from sqlalchemy.orm import Session

from src.models.claim import Claim
from src.models.member import Member
from src.models.plan import Plan


@dataclass
class MemberCoverage:
    """Tracks a member's coverage under a specific plan for COB determination."""

    plan_id: str
    plan_name: str
    relationship_to_subscriber: str  # self, spouse, child, other
    date_of_birth: date
    gender: str
    is_active_employee: bool
    is_medicare_entitled: bool
    coverage_type: str  # group, individual, medicare, medicaid, other
    effective_date: date
    termination_date: date | None
    is_this_plan: bool = False  # True for the plan being adjudicated


@dataclass
class COBResult:
    """Result of COB determination for a claim.
    payment_order: 1=primary, 2=secondary, 3=tertiary.
    """

    is_primary: bool
    payment_order: int
    other_payer_paid: float
    this_plan_responsibility: float
    cob_method: str  # standard, carve_out, maintenance_of_benefits
    explanation: str


# Modifiers that indicate standard vs non-duplication
COB_METHOD_STANDARD = "standard"
COB_METHOD_NON_DUPLICATION = "non_duplication"
COB_METHOD_CARVE_OUT = "carve_out"
COB_METHOD_MAINTENANCE_OF_BENEFITS = "maintenance_of_benefits"


def _determine_primary_coverage(
    coverages: list[MemberCoverage], service_date: date
) -> MemberCoverage | None:
    """
    Apply COB rules to determine primary coverage.
    Returns the coverage that should pay first.
    """
    # Filter to active coverages
    active = [
        c
        for c in coverages
        if service_date >= c.effective_date
        and (c.termination_date is None or service_date <= c.termination_date)
    ]
    if not active:
        return None
    if len(active) == 1:
        return active[0]

    # Medicare Secondary Payer (MSP): Medicare is secondary when other coverage exists
    medicare_coverage = next((c for c in active if c.is_medicare_entitled), None)
    non_medicare = [c for c in active if not c.is_medicare_entitled]

    if medicare_coverage and non_medicare:
        # Medicare pays last among these - primary is the non-Medicare with highest priority
        return _apply_standard_rules(non_medicare) or medicare_coverage

    # Standard rules: birthday, gender, active employee, dependent child order
    return _apply_standard_rules(active)


def _apply_standard_rules(coverages: list[MemberCoverage]) -> MemberCoverage | None:
    """Apply birthday rule, gender rule, active employee, dependent child order."""
    if len(coverages) == 1:
        return coverages[0]

    # Active/inactive employee: active employee's plan is primary
    active_employees = [c for c in coverages if c.is_active_employee]
    if len(active_employees) == 1:
        return active_employees[0]
    if len(active_employees) > 1:
        coverages = active_employees

    # Dependent child: order of birth (child's own plan, then custodial parent, etc.)
    # If both parents have coverage, use birthday rule on parents
    children = [c for c in coverages if c.relationship_to_subscriber == "child"]
    if children and len(coverages) > len(children):
        # Child: own plan first, then parents by birthday rule
        child_own = [c for c in coverages if c.relationship_to_subscriber == "self"]
        if child_own:
            return child_own[0]
        # Both parents: birthday rule
        parents = [c for c in coverages if c.relationship_to_subscriber in ("self", "spouse")]
        if len(parents) >= 2:
            return _birthday_rule(parents)

    # Birthday rule: plan of person with earlier birth date (month/day) is primary
    return _birthday_rule(coverages)


def _birthday_rule(coverages: list[MemberCoverage]) -> MemberCoverage:
    """Person with earlier birthday (month-day) determines primary; tie goes to gender rule."""
    if len(coverages) == 1:
        return coverages[0]

    def key(c: MemberCoverage) -> tuple[int, int]:
        return (c.date_of_birth.month, c.date_of_birth.day)

    sorted_by_bday = sorted(coverages, key=key)
    earliest = sorted_by_bday[0]
    ties = [c for c in sorted_by_bday if key(c) == key(earliest)]

    if len(ties) == 1:
        return earliest
    # Gender rule: male's plan is primary when birthdates tie (common in group contracts)
    male = next((c for c in ties if c.gender.upper() in ("M", "1")), None)
    return male if male else ties[0]


def process_cob(
    session: Session,
    claim: Claim,
    member: Member,
    plan: Plan,
    other_coverages: list[MemberCoverage],
    cob_method: str = COB_METHOD_STANDARD,
    other_payer_paid: float = 0.0,
) -> COBResult:
    """
    Run COB determination for a claim and member.
    Determines if this plan is primary and calculates payment responsibility.

    Args:
        session: SQLAlchemy session (from src.db.database)
        claim: The claim being adjudicated
        member: The member
        plan: This plan (the one we're adjudicating)
        other_coverages: List of other coverages the member has
        cob_method: standard, carve_out, or maintenance_of_benefits
        other_payer_paid: Amount already paid by primary payer (when this plan is secondary)

    Returns:
        COBResult with determination details
    """
    this_coverage = MemberCoverage(
        plan_id=plan.id,
        plan_name=plan.name,
        relationship_to_subscriber=member.relationship_to_subscriber,
        date_of_birth=member.date_of_birth,
        gender=member.gender,
        is_active_employee=member.is_active,
        is_medicare_entitled=False,  # Would come from member data if available
        coverage_type="group",
        effective_date=member.effective_date,
        termination_date=member.termination_date,
        is_this_plan=True,
    )

    all_coverages = [this_coverage] + other_coverages
    primary = _determine_primary_coverage(all_coverages, claim.service_date)

    if primary is None:
        return COBResult(
            is_primary=True,
            payment_order=1,
            other_payer_paid=0.0,
            this_plan_responsibility=claim.allowed_amount,
            cob_method=cob_method,
            explanation="No other active coverage; this plan is primary.",
        )

    is_primary = primary.is_this_plan
    if is_primary:
        payment_order = 1
        other_payer_paid = 0.0
        responsibility = claim.allowed_amount
        explanation = "This plan is primary payer per COB rules (birthday/gender/active employee/MSP)."
    else:
        payment_order = 2 if len(all_coverages) == 2 else 3
        # Standard COB: pay up to allowed minus what primary paid
        # Non-Duplication: do not pay more than would have been paid as primary
        if cob_method == COB_METHOD_NON_DUPLICATION:
            # Non-dup: this plan pays the lesser of (its normal liability) or (total - primary paid)
            # Simplified: responsibility = max(0, allowed - other_payer_paid)
            # but cannot exceed what we would have paid as primary
            responsibility = max(0.0, claim.allowed_amount - other_payer_paid)
            explanation = (
                f"Non-Duplication: Primary paid ${other_payer_paid:.2f}. "
                f"This plan responsibility: ${responsibility:.2f} (allowed minus primary)."
            )
        else:
            # Standard COB: secondary pays remainder up to its benefit
            responsibility = max(0.0, claim.allowed_amount - other_payer_paid)
            explanation = (
                f"Standard COB: This plan is secondary. Primary paid ${other_payer_paid:.2f}. "
                f"Remaining responsibility: ${responsibility:.2f}."
            )

    return COBResult(
        is_primary=is_primary,
        payment_order=payment_order,
        other_payer_paid=other_payer_paid,
        this_plan_responsibility=responsibility,
        cob_method=cob_method,
        explanation=explanation,
    )
