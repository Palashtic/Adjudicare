"""
Pydantic models for Kafka event payloads.
Each event includes a unique event_id, timestamp, and domain-specific fields.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class KafkaEvent(BaseModel):
    """Base event schema shared by all Kafka messages."""

    event_id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    source: str = "adjudicare"


class ClaimLifecycleEvent(KafkaEvent):
    """Published on every pipeline state transition."""

    event_type: str  # submitted, eligible, validated, priced, approved, denied, pended
    claim_id: str
    member_id: str
    provider_npi: str
    claim_type: str | None = None
    status: str
    step: str  # eligibility, rules, ncci, authorization, fraud, pricing, benefits, adjudication
    total_charges: float | None = None
    allowed_amount: float | None = None
    paid_amount: float | None = None
    denial_reason: str | None = None
    processing_note: str | None = None


class FraudAlertEvent(KafkaEvent):
    """Published when a claim's fraud score exceeds the configured threshold."""

    event_type: str = "fraud_alert"
    claim_id: str
    member_id: str
    provider_npi: str
    fraud_score: float
    fraud_flags: list[str] = Field(default_factory=list)
    total_charges: float
    service_date: str | None = None


class SLABreachEvent(KafkaEvent):
    """Published when a work queue item approaches or exceeds its SLA deadline."""

    event_type: str  # sla_warning (approaching) or sla_breach (exceeded)
    claim_id: str
    queue_item_id: int
    queue_type: str
    assigned_to: str | None = None
    sla_deadline: datetime
    hours_remaining: float
    priority: int


class AuditKafkaEvent(KafkaEvent):
    """Published for HIPAA audit trail events (PHI access, config changes, break-the-glass)."""

    event_type: str  # phi_access, config_change, break_glass, claim_action
    actor_id: str
    actor_role: str
    action: str
    resource_type: str
    resource_id: str | None = None
    description: str
    phi_accessed: bool = False
    break_glass: bool = False
