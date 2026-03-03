"""
Configurable rules engine for claims adjudication.
Each rule returns (passed: bool, reason: str | None).
Rules are evaluated in priority order; first failure stops processing.
"""

from datetime import date, timedelta
import logging

from sqlalchemy.orm import Session

from src.models.claim import Claim, ClaimLine
from src.models.member import Member
from src.models.plan import Plan, PlanBenefit
from src.models.provider import Provider
from src.utils.codes import validate_icd10, validate_cpt, SAMPLE_CPT_CODES
from src.utils.constants import (
    ClaimStatus,
    DenialReason,
    TIMELY_FILING_DAYS,
    NetworkStatus,
)

logger = logging.getLogger(__name__)


class RuleResult:
    def __init__(self, passed: bool, reason: str | None = None, denial_code: str | None = None):
        self.passed = passed
        self.reason = reason
        self.denial_code = denial_code


class RulesEngine:
    def __init__(self, db: Session):
        self.db = db

    def run_all_rules(self, claim: Claim, member: Member, plan: Plan) -> list[RuleResult]:
        provider = self.db.query(Provider).filter(Provider.npi == claim.provider_npi).first()

        rules = [
            ("timely_filing", self.check_timely_filing),
            ("duplicate_claim", self.check_duplicate),
            ("code_validation", self.check_codes),
            ("provider_validation", self.check_provider),
            ("service_coverage", self.check_service_covered),
            ("prior_authorization", self.check_prior_auth),
            ("amount_validation", self.check_amounts),
        ]

        results = []
        for rule_name, rule_fn in rules:
            try:
                result = rule_fn(claim, member, plan, provider)
                results.append(result)
                if not result.passed:
                    logger.info("Claim %s failed rule '%s': %s", claim.id, rule_name, result.reason)
                    break
            except Exception as e:
                logger.error("Rule '%s' raised exception for claim %s: %s", rule_name, claim.id, e)
                results.append(RuleResult(False, f"Rule engine error: {rule_name}", "ERR"))
                break

        return results

    def check_timely_filing(
        self, claim: Claim, member: Member, plan: Plan, provider: Provider | None
    ) -> RuleResult:
        deadline = claim.service_date + timedelta(days=TIMELY_FILING_DAYS)
        if claim.submission_date > deadline:
            return RuleResult(
                False,
                f"Claim submitted {(claim.submission_date - deadline).days} days past timely filing limit",
                DenialReason.TIMELY_FILING.value,
            )
        return RuleResult(True)

    def check_duplicate(
        self, claim: Claim, member: Member, plan: Plan, provider: Provider | None
    ) -> RuleResult:
        existing = (
            self.db.query(Claim)
            .filter(
                Claim.member_id == claim.member_id,
                Claim.provider_npi == claim.provider_npi,
                Claim.service_date == claim.service_date,
                Claim.primary_icd10 == claim.primary_icd10,
                Claim.id != claim.id,
                Claim.status.notin_([ClaimStatus.DENIED.value]),
            )
            .first()
        )
        if existing:
            cpt_codes_new = {line.cpt_code for line in claim.lines}
            cpt_codes_existing = {line.cpt_code for line in existing.lines}
            if cpt_codes_new & cpt_codes_existing:
                return RuleResult(
                    False,
                    f"Duplicate of claim {existing.id}",
                    DenialReason.DUPLICATE_CLAIM.value,
                )
        return RuleResult(True)

    def check_codes(
        self, claim: Claim, member: Member, plan: Plan, provider: Provider | None
    ) -> RuleResult:
        if not validate_icd10(claim.primary_icd10):
            return RuleResult(
                False,
                f"Invalid primary ICD-10 code: {claim.primary_icd10}",
                DenialReason.INVALID_CODE.value,
            )

        if claim.secondary_icd10 and not validate_icd10(claim.secondary_icd10):
            return RuleResult(
                False,
                f"Invalid secondary ICD-10 code: {claim.secondary_icd10}",
                DenialReason.INVALID_CODE.value,
            )

        for line in claim.lines:
            if not validate_cpt(line.cpt_code):
                return RuleResult(
                    False,
                    f"Invalid CPT code on line {line.line_number}: {line.cpt_code}",
                    DenialReason.INVALID_CODE.value,
                )

        return RuleResult(True)

    def check_provider(
        self, claim: Claim, member: Member, plan: Plan, provider: Provider | None
    ) -> RuleResult:
        if not provider:
            return RuleResult(
                False,
                f"Provider NPI {claim.provider_npi} not found",
                DenialReason.INVALID_PROVIDER.value,
            )
        if not provider.is_active:
            return RuleResult(
                False,
                f"Provider NPI {claim.provider_npi} is inactive",
                DenialReason.INVALID_PROVIDER.value,
            )
        return RuleResult(True)

    def check_service_covered(
        self, claim: Claim, member: Member, plan: Plan, provider: Provider | None
    ) -> RuleResult:
        for line in claim.lines:
            cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
            if cpt_info:
                category = cpt_info["category"]
                benefit = (
                    self.db.query(PlanBenefit)
                    .filter(
                        PlanBenefit.plan_id == plan.id,
                        PlanBenefit.service_category == category,
                    )
                    .first()
                )
                if benefit and not benefit.is_covered:
                    return RuleResult(
                        False,
                        f"Service category '{category}' is not covered under plan {plan.id}",
                        DenialReason.NOT_COVERED.value,
                    )
        return RuleResult(True)

    def check_prior_auth(
        self, claim: Claim, member: Member, plan: Plan, provider: Provider | None
    ) -> RuleResult:
        for line in claim.lines:
            cpt_info = SAMPLE_CPT_CODES.get(line.cpt_code)
            if cpt_info:
                category = cpt_info["category"]
                benefit = (
                    self.db.query(PlanBenefit)
                    .filter(
                        PlanBenefit.plan_id == plan.id,
                        PlanBenefit.service_category == category,
                    )
                    .first()
                )
                if benefit and benefit.requires_prior_auth and not claim.prior_auth_number:
                    return RuleResult(
                        False,
                        f"Prior authorization required for '{category}' services",
                        DenialReason.PRIOR_AUTH_REQUIRED.value,
                    )
        return RuleResult(True)

    def check_amounts(
        self, claim: Claim, member: Member, plan: Plan, provider: Provider | None
    ) -> RuleResult:
        if claim.total_charge_amount <= 0:
            return RuleResult(False, "Claim total charge amount must be positive", "AMT")

        for line in claim.lines:
            if line.charge_amount <= 0:
                return RuleResult(
                    False,
                    f"Line {line.line_number} charge amount must be positive",
                    "AMT",
                )

        line_total = sum(line.charge_amount * line.quantity for line in claim.lines)
        if abs(line_total - claim.total_charge_amount) > 0.01:
            claim.total_charge_amount = line_total

        return RuleResult(True)

    def determine_network_status(self, provider: Provider | None) -> str:
        if not provider:
            return NetworkStatus.OUT_OF_NETWORK.value
        return provider.network_status
