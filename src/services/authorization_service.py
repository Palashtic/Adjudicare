"""
Prior authorization and referral management service.
Handles creation, approval, denial, and validation of prior authorizations
and referrals for HMO plans.
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy.orm import Session

from src.models.authorization import PriorAuthorization, Referral
from src.models.claim import Claim
from src.models.member import Member
from src.models.plan import Plan, PlanBenefit
from src.utils.codes import SAMPLE_CPT_CODES, get_cpt_details

logger = logging.getLogger(__name__)


@dataclass
class AuthCheckResult:
    """Result of an authorization check."""

    auth_required: bool
    auth_found: bool
    auth_valid: bool
    auth_id: str | None
    remaining_units: int
    message: str


@dataclass
class CreateAuthOptions:
    """Optional parameters for creating a prior authorization."""

    secondary_icd10: str | None = None
    requesting_provider_npi: str | None = None
    clinical_summary: str | None = None
    urgency: str = "standard"
    place_of_service: str = "11"


class AuthorizationService:
    """Manages prior authorizations and referrals."""

    def __init__(self, db: Session):
        self.db = db

    def create_authorization(
        self,
        member_id: str,
        provider_npi: str,
        primary_icd10: str,
        requested_cpt_codes: str | list[str],
        requested_service_category: str,
        service_start_date: date,
        service_end_date: date,
        requested_units: int = 1,
        requested_visits: int = 1,
        options: CreateAuthOptions | None = None,
    ) -> PriorAuthorization:
        """Create a new prior authorization request."""
        opts = options or CreateAuthOptions()
        auth_id = f"AUTH-{uuid.uuid4().hex[:12].upper()}"

        if isinstance(requested_cpt_codes, list):
            requested_cpt_codes_str = ",".join(requested_cpt_codes)
        else:
            requested_cpt_codes_str = requested_cpt_codes

        auth = PriorAuthorization(
            id=auth_id,
            member_id=member_id,
            provider_npi=provider_npi,
            requesting_provider_npi=opts.requesting_provider_npi or provider_npi,
            status="pending",
            urgency=opts.urgency,
            auth_type="prior_auth",
            primary_icd10=primary_icd10,
            secondary_icd10=opts.secondary_icd10,
            requested_cpt_codes=requested_cpt_codes_str,
            requested_service_category=requested_service_category,
            clinical_summary=opts.clinical_summary,
            requested_units=requested_units,
            requested_visits=requested_visits,
            service_start_date=service_start_date,
            service_end_date=service_end_date,
            place_of_service=opts.place_of_service,
        )
        self.db.add(auth)
        self.db.flush()

        logger.info(
            "Created prior auth %s for member %s, category %s",
            auth_id,
            member_id,
            requested_service_category,
        )
        return auth

    def approve_authorization(
        self,
        auth_id: str,
        approved_units: int | None = None,
        approved_visits: int | None = None,
        approved_amount: float | None = None,
        expiration_date: date | None = None,
        decision_reason: str | None = None,
        reviewer_id: str | None = None,
        review_type: str = "auto",
    ) -> PriorAuthorization | None:
        """Approve a pending prior authorization."""
        auth = self.db.query(PriorAuthorization).filter(PriorAuthorization.id == auth_id).first()
        if not auth:
            logger.warning("Prior auth %s not found for approval", auth_id)
            return None
        if auth.status != "pending":
            logger.warning("Prior auth %s is not pending (status=%s)", auth_id, auth.status)
            return None

        auth.status = "approved"
        auth.approved_units = approved_units if approved_units is not None else auth.requested_units
        auth.approved_visits = approved_visits if approved_visits is not None else auth.requested_visits
        auth.approved_amount = approved_amount
        auth.expiration_date = expiration_date or auth.service_end_date
        auth.decision_date = date.today()
        auth.decision_reason = decision_reason
        auth.reviewer_id = reviewer_id
        auth.review_type = review_type

        self.db.flush()
        logger.info("Approved prior auth %s", auth_id)
        return auth

    def deny_authorization(
        self,
        auth_id: str,
        denial_reason: str | None = None,
        denial_reason_code: str | None = None,
        reviewer_id: str | None = None,
        review_type: str = "auto",
    ) -> PriorAuthorization | None:
        """Deny a pending prior authorization."""
        auth = self.db.query(PriorAuthorization).filter(PriorAuthorization.id == auth_id).first()
        if not auth:
            logger.warning("Prior auth %s not found for denial", auth_id)
            return None
        if auth.status != "pending":
            logger.warning("Prior auth %s is not pending (status=%s)", auth_id, auth.status)
            return None

        auth.status = "denied"
        auth.decision_date = date.today()
        auth.decision_reason = denial_reason
        auth.denial_reason_code = denial_reason_code
        auth.reviewer_id = reviewer_id
        auth.review_type = review_type

        self.db.flush()
        logger.info("Denied prior auth %s: %s", auth_id, denial_reason)
        return auth

    def check_authorization_required(
        self,
        claim: Claim,
        plan: Plan,
    ) -> AuthCheckResult:
        """
        Check if prior authorization is required for this claim based on
        PlanBenefit.requires_prior_auth for the claim's service category.
        """
        service_categories = self._get_claim_service_categories(claim)
        auth_required_for_any = False

        for category in service_categories:
            benefit = (
                self.db.query(PlanBenefit)
                .filter(
                    PlanBenefit.plan_id == plan.id,
                    PlanBenefit.service_category == category,
                )
                .first()
            )
            if benefit and benefit.requires_prior_auth:
                auth_required_for_any = True
                break

        if not auth_required_for_any:
            return AuthCheckResult(
                auth_required=False,
                auth_found=False,
                auth_valid=True,
                auth_id=None,
                remaining_units=0,
                message="Prior authorization not required for this service category",
            )

        # Auth required - check if claim has valid auth
        validation = self.validate_claim_authorization(claim)
        return AuthCheckResult(
            auth_required=True,
            auth_found=validation.auth_found,
            auth_valid=validation.auth_valid,
            auth_id=validation.auth_id,
            remaining_units=validation.remaining_units,
            message=validation.message,
        )

    def validate_claim_authorization(self, claim: Claim) -> AuthCheckResult:
        """Validate that a claim has valid prior authorization when required."""
        auth_number = claim.prior_auth_number
        if not auth_number:
            return AuthCheckResult(
                auth_required=True,
                auth_found=False,
                auth_valid=False,
                auth_id=None,
                remaining_units=0,
                message="Prior authorization required but none provided",
            )

        auth = self.db.query(PriorAuthorization).filter(PriorAuthorization.id == auth_number).first()
        if not auth:
            return AuthCheckResult(
                auth_required=True,
                auth_found=False,
                auth_valid=False,
                auth_id=None,
                remaining_units=0,
                message=f"Prior authorization {auth_number} not found",
            )

        if auth.member_id != claim.member_id:
            return AuthCheckResult(
                auth_required=True,
                auth_found=True,
                auth_valid=False,
                auth_id=auth.id,
                remaining_units=auth.remaining_units,
                message="Prior authorization does not match member",
            )

        # Validate each line
        for line in claim.lines:
            if not auth.is_valid_for_claim(claim.service_date, line.cpt_code):
                return AuthCheckResult(
                    auth_required=True,
                    auth_found=True,
                    auth_valid=False,
                    auth_id=auth.id,
                    remaining_units=auth.remaining_units,
                    message=f"Prior auth invalid for CPT {line.cpt_code} on service date {claim.service_date}",
                )

        return AuthCheckResult(
            auth_required=True,
            auth_found=True,
            auth_valid=True,
            auth_id=auth.id,
            remaining_units=auth.remaining_units,
            message="Prior authorization valid",
        )

    def consume_authorization(
        self,
        auth_id: str,
        units_used: int = 0,
        visits_used: int = 1,
    ) -> PriorAuthorization | None:
        """Decrement used_units/used_visits on an authorization (consume it)."""
        auth = self.db.query(PriorAuthorization).filter(PriorAuthorization.id == auth_id).first()
        if not auth:
            logger.warning("Prior auth %s not found for consume", auth_id)
            return None

        auth.used_units += units_used
        auth.used_visits += visits_used

        self.db.flush()
        logger.info(
            "Consumed auth %s: +%d units, +%d visits (remaining: %d units, %d visits)",
            auth_id,
            units_used,
            visits_used,
            auth.remaining_units,
            auth.remaining_visits,
        )
        return auth

    def create_referral(
        self,
        member_id: str,
        referring_provider_npi: str,
        referred_to_specialty: str,
        primary_icd10: str,
        effective_date: date,
        expiration_date: date,
        referred_to_provider_npi: str | None = None,
        authorized_visits: int = 1,
        reason: str | None = None,
    ) -> Referral:
        """Create a referral (e.g., for HMO when requires_referral is True)."""
        referral_id = f"REF-{uuid.uuid4().hex[:12].upper()}"

        referral = Referral(
            id=referral_id,
            member_id=member_id,
            referring_provider_npi=referring_provider_npi,
            referred_to_provider_npi=referred_to_provider_npi,
            referred_to_specialty=referred_to_specialty,
            primary_icd10=primary_icd10,
            reason=reason,
            status="active",
            authorized_visits=authorized_visits,
            effective_date=effective_date,
            expiration_date=expiration_date,
        )
        self.db.add(referral)
        self.db.flush()

        logger.info(
            "Created referral %s for member %s to %s",
            referral_id,
            member_id,
            referred_to_specialty,
        )
        return referral

    def check_referral_required(
        self,
        claim: Claim,
        plan: Plan,
    ) -> tuple[bool, str]:
        """
        Check if a referral is required for this claim (e.g., HMO with requires_referral).
        Returns (required, message).
        """
        if plan.plan_type and plan.plan_type.upper() != "HMO":
            return False, "Referral not required for non-HMO plan"

        for category in self._get_claim_service_categories(claim):
            required, msg = self._check_referral_for_category(claim, plan, category)
            if required is not None:
                return required, msg
        return False, "Referral not required for this service category"

    def _check_referral_for_category(
        self, claim: Claim, plan: Plan, category: str
    ) -> tuple[bool | None, str]:
        """
        Check referral requirement for a single service category.
        Returns (None, _) if category does not require referral, else (required, message).
        """
        benefit = (
            self.db.query(PlanBenefit)
            .filter(
                PlanBenefit.plan_id == plan.id,
                PlanBenefit.service_category == category,
            )
            .first()
        )
        if not benefit or not benefit.requires_referral:
            return None, ""

        if not claim.referral_number:
            return True, f"Referral required for service category '{category}'"
        if self._validate_referral(claim):
            return True, self._get_referral_validation_message(claim)
        return False, "Valid referral on file"

    def _validate_referral(self, claim: Claim) -> bool:
        """Return False if referral is valid, True if invalid (required but missing/invalid)."""
        referral = self.db.query(Referral).filter(Referral.id == claim.referral_number).first()
        if not referral or referral.member_id != claim.member_id:
            return True
        if referral.status != "active" or referral.remaining_visits <= 0:
            return True
        if claim.service_date < referral.effective_date or claim.service_date > referral.expiration_date:
            return True
        return False

    def _get_referral_validation_message(self, claim: Claim) -> str:
        """Get validation message for claim's referral."""
        referral = self.db.query(Referral).filter(Referral.id == claim.referral_number).first()
        if not referral or referral.member_id != claim.member_id:
            return "Invalid or missing referral"
        if referral.status != "active" or referral.remaining_visits <= 0:
            return "Referral expired or exhausted"
        if claim.service_date < referral.effective_date or claim.service_date > referral.expiration_date:
            return "Service date outside referral validity period"
        return "Valid referral on file"

    def _get_claim_service_categories(self, claim: Claim) -> set[str]:
        """Get service categories for all CPT codes on the claim."""
        categories: set[str] = set()
        for line in claim.lines:
            cpt_info = get_cpt_details(line.cpt_code)
            if cpt_info and "category" in cpt_info:
                categories.add(cpt_info["category"])
            else:
                categories.add("Other")
        return categories
