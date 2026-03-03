"""
Main claims processing pipeline.
Orchestrates: intake → validation → eligibility → NCCI edits → authorization check →
pricing → benefit calculation → fraud scoring → adjudication → EOB generation →
queue management for pended claims.
"""

import asyncio
import logging
import uuid
from datetime import date

from sqlalchemy.orm import Session

from config.settings import settings
from src.models.claim import Claim, ClaimLine
from src.models.member import Member
from src.models.plan import Plan
from src.models.provider import Provider
from src.schemas.claim import ClaimCreate, AdjudicationResult
from src.schemas.kafka_events import ClaimLifecycleEvent, FraudAlertEvent
from src.services.eligibility_service import EligibilityService
from src.services.rules_engine import RulesEngine
from src.services.benefit_calculator import BenefitCalculator
from src.services.fraud_detector import FraudDetector
from src.services.eob_generator import EOBGenerator
from src.utils.constants import ClaimStatus, AdjudicationAction

logger = logging.getLogger(__name__)


def _fire_kafka(coro):
    """Schedule an async Kafka publish from synchronous code without blocking."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(coro)
        else:
            loop.run_until_complete(coro)
    except RuntimeError:
        pass


def _try_import_ncci():
    try:
        from src.services.ncci_editor import NCCIEditor
        return NCCIEditor
    except ImportError:
        return None


def _try_import_pricer():
    try:
        from src.services.pricer import Pricer
        return Pricer
    except ImportError:
        return None


def _try_import_auth():
    try:
        from src.services.authorization_service import AuthorizationService
        return AuthorizationService
    except ImportError:
        return None


def _try_import_queue():
    try:
        from src.services.queue_manager import QueueManager
        return QueueManager
    except ImportError:
        return None


def _try_import_audit():
    try:
        from src.services.audit_service import AuditService
        return AuditService
    except ImportError:
        return None


class ClaimsProcessor:
    def __init__(self, db: Session):
        self.db = db
        self.eligibility_service = EligibilityService(db)
        self.rules_engine = RulesEngine(db)
        self.benefit_calculator = BenefitCalculator(db)
        self.fraud_detector = FraudDetector(db)
        self.eob_generator = EOBGenerator(db)

        NCCIEditor = _try_import_ncci()
        self.ncci_editor = NCCIEditor(db) if NCCIEditor else None

        Pricer = _try_import_pricer()
        self.pricer = Pricer(db) if Pricer else None

        AuthService = _try_import_auth()
        self.auth_service = AuthService(db) if AuthService else None

        QueueMgr = _try_import_queue()
        self.queue_manager = QueueMgr(db) if QueueMgr else None

        AuditSvc = _try_import_audit()
        self.audit_service = AuditSvc(db) if AuditSvc else None

    def submit_claim(self, claim_data: ClaimCreate) -> Claim:
        claim_id = f"CLM-{uuid.uuid4().hex[:12].upper()}"

        total_charge = sum(
            line.charge_amount * line.quantity for line in claim_data.lines
        )

        claim = Claim(
            id=claim_id,
            member_id=claim_data.member_id,
            provider_npi=claim_data.provider_npi,
            claim_type=claim_data.claim_type,
            status=ClaimStatus.SUBMITTED.value,
            service_date=claim_data.service_date,
            submission_date=date.today(),
            place_of_service=claim_data.place_of_service,
            primary_icd10=claim_data.primary_icd10,
            secondary_icd10=claim_data.secondary_icd10,
            tertiary_icd10=claim_data.tertiary_icd10,
            total_charge_amount=total_charge,
            prior_auth_number=claim_data.prior_auth_number,
            referral_number=claim_data.referral_number,
        )

        for idx, line_data in enumerate(claim_data.lines, start=1):
            claim_line = ClaimLine(
                claim_id=claim_id,
                line_number=idx,
                cpt_code=line_data.cpt_code,
                modifier=line_data.modifier,
                quantity=line_data.quantity,
                charge_amount=line_data.charge_amount,
                icd10_pointer=line_data.icd10_pointer,
                place_of_service=line_data.place_of_service,
                rendering_provider_npi=line_data.rendering_provider_npi,
            )
            claim.lines.append(claim_line)

        self.db.add(claim)
        self.db.flush()

        logger.info("Claim %s submitted for member %s", claim_id, claim_data.member_id)
        return claim

    def process_claim(self, claim: Claim) -> AdjudicationResult:
        processing_notes: list[str] = []
        processing_notes.append(f"Processing claim {claim.id}")

        # step 1: eligibility verification
        eligibility = self.eligibility_service.check_eligibility(
            claim.member_id, claim.service_date
        )
        if not eligibility.is_eligible:
            return self._deny_claim(
                claim, eligibility.reason or "Member not eligible", processing_notes
            )

        claim.status = ClaimStatus.ELIGIBLE.value
        processing_notes.append("Eligibility verified")

        self._publish_lifecycle(claim, "eligible", "eligibility", "Eligibility verified")

        member = self.db.query(Member).filter(Member.id == claim.member_id).first()
        plan = self.db.query(Plan).filter(Plan.id == member.plan_id).first()
        provider = self.db.query(Provider).filter(Provider.npi == claim.provider_npi).first()

        # set network status
        claim.network_status = self.rules_engine.determine_network_status(provider)
        processing_notes.append(f"Network status: {claim.network_status}")

        # step 2: business rules engine
        rule_results = self.rules_engine.run_all_rules(claim, member, plan)
        failed_rules = [r for r in rule_results if not r.passed]
        if failed_rules:
            first_failure = failed_rules[0]
            return self._deny_claim(
                claim, first_failure.reason, processing_notes, first_failure.denial_code
            )

        claim.status = ClaimStatus.VALIDATED.value
        processing_notes.append(f"All {len(rule_results)} business rules passed")

        self._publish_lifecycle(claim, "validated", "rules", f"All {len(rule_results)} rules passed")

        # step 3: NCCI edits (if available)
        if self.ncci_editor:
            try:
                ncci_result = self.ncci_editor.validate_claim(claim)
                if ncci_result.violations:
                    self.ncci_editor.apply_edits(claim, ncci_result)
                    violation_count = len(ncci_result.violations)
                    processing_notes.append(f"NCCI edits applied: {violation_count} edit(s)")
                    for action in ncci_result.recommended_actions:
                        processing_notes.append(f"  NCCI: {action}")
                else:
                    processing_notes.append("NCCI edits: all clear")
            except Exception as e:
                logger.warning("NCCI edit check failed for %s: %s", claim.id, e)
                processing_notes.append(f"NCCI edits: skipped ({e})")

        # step 4: authorization check (if available)
        if self.auth_service:
            try:
                auth_check = self.auth_service.check_authorization_required(claim, plan)
                if hasattr(auth_check, 'auth_required') and auth_check.auth_required:
                    if not auth_check.auth_found or not auth_check.auth_valid:
                        return self._deny_claim(
                            claim,
                            auth_check.message or "Prior authorization required",
                            processing_notes,
                            "prior_authorization_required",
                        )
                    processing_notes.append(f"Prior authorization validated: {auth_check.auth_id}")
                    if auth_check.auth_id:
                        self.auth_service.consume_authorization(auth_check.auth_id, 1, 1)
                else:
                    processing_notes.append("No prior authorization required")
            except Exception as e:
                logger.warning("Auth check failed for %s: %s", claim.id, e)
                processing_notes.append(f"Auth check: skipped ({e})")

        # step 5: fraud detection
        fraud_score, fraud_flags = self.fraud_detector.score_claim(claim, member)
        claim.fraud_score = fraud_score
        claim.fraud_flags = ",".join(fraud_flags) if fraud_flags else None

        if fraud_score >= settings.fraud_score_threshold:
            claim.status = ClaimStatus.FLAGGED_FRAUD.value
            processing_notes.append(
                f"Flagged for fraud review (score: {fraud_score:.4f})"
            )

            self._publish_lifecycle(claim, "flagged_fraud", "fraud", f"Score {fraud_score:.4f}")
            self._publish_fraud_alert(claim, fraud_score, fraud_flags)

            result = self._pend_claim(claim, fraud_score, fraud_flags, processing_notes)
            self._enqueue_for_review(claim, "fraud_review", f"Fraud score {fraud_score:.4f}", 2)
            return result

        processing_notes.append(f"Fraud score: {fraud_score:.4f} (below threshold)")

        # step 6: pricing (use enhanced pricer if available, else fall back to benefit calculator)
        if self.pricer:
            try:
                pricing_result = self.pricer.price_claim(claim, provider, plan)
                if pricing_result and hasattr(pricing_result, 'total_allowed'):
                    claim.allowed_amount = pricing_result.total_allowed
                    processing_notes.append(
                        f"Priced via {pricing_result.method_used}: "
                        f"allowed ${pricing_result.total_allowed:,.2f} "
                        f"(discount ${pricing_result.discount_amount:,.2f})"
                    )
            except Exception as e:
                logger.warning("Pricer failed for %s, using benefit calculator: %s", claim.id, e)
                processing_notes.append(f"Pricer: fell back to standard ({e})")

        # step 7: benefit calculation (cost sharing)
        cost_share = self.benefit_calculator.calculate(claim, member, plan, provider)
        claim.is_preventive = cost_share.is_preventive
        processing_notes.extend(cost_share.notes)

        # step 8: apply amounts
        claim.allowed_amount = cost_share.allowed_amount
        claim.paid_amount = cost_share.plan_paid
        claim.member_responsibility = cost_share.member_responsibility
        claim.copay_amount = cost_share.copay
        claim.coinsurance_amount = cost_share.coinsurance
        claim.deductible_amount = cost_share.deductible_applied

        self._distribute_line_payments(claim, cost_share)

        claim.status = ClaimStatus.APPROVED.value
        claim.adjudication_date = date.today()
        processing_notes.append("Claim approved")

        self._publish_lifecycle(claim, "approved", "adjudication", "Claim approved")

        # step 9: generate EOB
        eob = self.eob_generator.generate(claim, member, plan, provider, cost_share)
        processing_notes.append(f"EOB generated: {eob.id}")

        # step 10: audit trail
        self._log_adjudication(claim, "approved")

        self.db.commit()

        return AdjudicationResult(
            claim_id=claim.id,
            status=claim.status,
            action=AdjudicationAction.PAY.value,
            total_charges=claim.total_charge_amount,
            allowed_amount=claim.allowed_amount,
            plan_paid=claim.paid_amount,
            member_responsibility=claim.member_responsibility,
            copay=claim.copay_amount,
            coinsurance=claim.coinsurance_amount,
            deductible_applied=claim.deductible_amount,
            fraud_score=claim.fraud_score,
            fraud_flags=fraud_flags,
            eob_id=eob.id,
            processing_notes=processing_notes,
        )

    def submit_and_process(self, claim_data: ClaimCreate) -> AdjudicationResult:
        claim = self.submit_claim(claim_data)
        return self.process_claim(claim)

    def _deny_claim(
        self,
        claim: Claim,
        reason: str,
        notes: list[str],
        denial_code: str | None = None,
    ) -> AdjudicationResult:
        claim.status = ClaimStatus.DENIED.value
        claim.denial_reason = reason
        claim.denial_code = denial_code
        claim.adjudication_date = date.today()
        notes.append(f"DENIED: {reason}")

        self._publish_lifecycle(claim, "denied", "adjudication", reason)

        self._log_adjudication(claim, "denied")
        self.db.commit()

        return AdjudicationResult(
            claim_id=claim.id,
            status=ClaimStatus.DENIED.value,
            action=AdjudicationAction.DENY.value,
            total_charges=claim.total_charge_amount,
            allowed_amount=0.0,
            plan_paid=0.0,
            member_responsibility=0.0,
            copay=0.0,
            coinsurance=0.0,
            deductible_applied=0.0,
            fraud_score=claim.fraud_score,
            fraud_flags=[],
            denial_reason=reason,
            processing_notes=notes,
        )

    def _pend_claim(
        self,
        claim: Claim,
        fraud_score: float,
        fraud_flags: list[str],
        notes: list[str],
    ) -> AdjudicationResult:
        claim.status = ClaimStatus.PENDING_REVIEW.value
        notes.append("Claim pended for manual fraud review")

        self._publish_lifecycle(claim, "pended", "adjudication", "Pended for review")

        self._log_adjudication(claim, "pended")
        self.db.commit()

        return AdjudicationResult(
            claim_id=claim.id,
            status=ClaimStatus.PENDING_REVIEW.value,
            action=AdjudicationAction.PEND.value,
            total_charges=claim.total_charge_amount,
            allowed_amount=0.0,
            plan_paid=0.0,
            member_responsibility=0.0,
            copay=0.0,
            coinsurance=0.0,
            deductible_applied=0.0,
            fraud_score=fraud_score,
            fraud_flags=fraud_flags,
            processing_notes=notes,
        )

    def _distribute_line_payments(self, claim: Claim, cost_share) -> None:
        total_allowed = cost_share.allowed_amount
        if total_allowed <= 0:
            return

        for line in claim.lines:
            proportion = line.allowed_amount / total_allowed if total_allowed else 0
            line.paid_amount = round(cost_share.plan_paid * proportion, 2)
            line.adjudication_status = "approved"

    def _enqueue_for_review(
        self, claim: Claim, queue_type: str, reason: str, priority: int
    ) -> None:
        if not self.queue_manager:
            return
        try:
            self.queue_manager.enqueue(
                claim_id=claim.id,
                queue_type=queue_type,
                pend_reason=reason,
                priority=priority,
                sla_hours=4 if queue_type == "fraud_review" else 48,
            )
        except Exception as e:
            logger.warning("Failed to enqueue claim %s: %s", claim.id, e)

    def _log_adjudication(self, claim: Claim, action: str) -> None:
        if not self.audit_service:
            return
        try:
            self.audit_service.log_claim_action(
                actor_id="system",
                actor_role="auto_adjudicator",
                claim_id=claim.id,
                action=action,
                description=f"Claim {claim.id} {action}: ${claim.total_charge_amount:,.2f}",
            )
        except Exception as e:
            logger.debug("Audit log failed for claim %s: %s", claim.id, e)

    def _publish_lifecycle(
        self, claim: Claim, event_type: str, step: str, note: str | None = None
    ) -> None:
        from src.services.kafka_producer import publish_lifecycle_event

        event = ClaimLifecycleEvent(
            event_type=event_type,
            claim_id=claim.id,
            member_id=claim.member_id,
            provider_npi=claim.provider_npi,
            claim_type=claim.claim_type,
            status=claim.status,
            step=step,
            total_charges=claim.total_charge_amount,
            allowed_amount=claim.allowed_amount,
            paid_amount=claim.paid_amount,
            denial_reason=claim.denial_reason,
            processing_note=note,
        )
        _fire_kafka(publish_lifecycle_event(event))

    def _publish_fraud_alert(
        self, claim: Claim, fraud_score: float, fraud_flags: list[str]
    ) -> None:
        from src.services.kafka_producer import publish_fraud_alert

        event = FraudAlertEvent(
            claim_id=claim.id,
            member_id=claim.member_id,
            provider_npi=claim.provider_npi,
            fraud_score=fraud_score,
            fraud_flags=fraud_flags,
            total_charges=claim.total_charge_amount,
            service_date=str(claim.service_date) if claim.service_date else None,
        )
        _fire_kafka(publish_fraud_alert(event))
