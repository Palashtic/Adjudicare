"""
Singleton Kafka producer wrapping aiokafka.AIOKafkaProducer.
Publishes lifecycle, fraud, SLA, and audit events to Kafka topics.
Gracefully no-ops when Kafka is disabled — zero regression for existing users.
"""

import json
import logging
from datetime import datetime

from config.settings import settings

logger = logging.getLogger(__name__)

_producer = None
_started = False

TOPIC_LIFECYCLE = "claims.lifecycle"
TOPIC_FRAUD_ALERTS = "claims.fraud-alerts"
TOPIC_SLA_BREACHES = "claims.sla-breaches"
TOPIC_AUDIT = "claims.audit"
TOPIC_INGEST = "claims.ingest"


def _serialize(value: dict) -> bytes:
    """JSON-serialize a dict to UTF-8 bytes, converting datetimes to ISO 8601."""

    def _default(obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

    return json.dumps(value, default=_default).encode("utf-8")


async def start_producer() -> None:
    """Initialize and start the Kafka producer. No-op if Kafka is disabled."""
    global _producer, _started
    if not settings.kafka_enabled:
        logger.info("Kafka disabled — producer will no-op")
        return

    try:
        from aiokafka import AIOKafkaProducer  # noqa: F811
    except ImportError:
        logger.warning("aiokafka not installed — Kafka producer disabled")
        return

    _producer = AIOKafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=_serialize,
        key_serializer=lambda k: k.encode("utf-8") if k else None,
        acks="all",
        retry_backoff_ms=100,
        request_timeout_ms=5000,
    )
    await _producer.start()
    _started = True
    logger.info("Kafka producer started (brokers: %s)", settings.kafka_bootstrap_servers)


async def stop_producer() -> None:
    """Flush and stop the Kafka producer."""
    global _producer, _started
    if _producer and _started:
        await _producer.stop()
        _started = False
        logger.info("Kafka producer stopped")


async def _publish(topic: str, key: str, value: dict) -> None:
    """Internal publish helper — silently no-ops when Kafka is unavailable."""
    if not _started or _producer is None:
        return
    try:
        await _producer.send_and_wait(topic, key=key, value=value)
        logger.debug("Published to %s (key=%s)", topic, key)
    except Exception as e:
        logger.warning("Kafka publish failed (%s): %s", topic, e)


async def publish_lifecycle_event(event) -> None:
    """Publish a claim lifecycle state transition event."""
    await _publish(TOPIC_LIFECYCLE, event.claim_id, event.model_dump())


async def publish_fraud_alert(event) -> None:
    """Publish a fraud alert when score exceeds threshold."""
    await _publish(TOPIC_FRAUD_ALERTS, event.claim_id, event.model_dump())


async def publish_sla_breach(event) -> None:
    """Publish an SLA breach or warning event."""
    await _publish(TOPIC_SLA_BREACHES, event.claim_id, event.model_dump())


async def publish_audit_event(event) -> None:
    """Publish a HIPAA audit event (PHI access, config change, etc.)."""
    await _publish(TOPIC_AUDIT, event.actor_id, event.model_dump())
