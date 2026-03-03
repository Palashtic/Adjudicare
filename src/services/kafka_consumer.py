"""
Async Kafka consumer that listens on `claims.ingest` for inbound claims.
Deserializes JSON payloads and feeds them into the claims processing pipeline.
Runs as a background task in FastAPI's lifespan context.
"""

import asyncio
import json
import logging

from config.settings import settings

logger = logging.getLogger(__name__)

_consumer = None
_consumer_task: asyncio.Task | None = None


async def _process_message(raw: bytes) -> None:
    """Deserialize a Kafka message and submit it through the claims pipeline."""
    from src.db.database import SessionLocal
    from src.schemas.claim import ClaimCreate
    from src.services.claims_processor import ClaimsProcessor

    try:
        payload = json.loads(raw.decode("utf-8"))
        claim_data = ClaimCreate(**payload)
    except Exception as e:
        logger.error("Invalid claim payload from Kafka: %s", e)
        return

    db = SessionLocal()
    try:
        processor = ClaimsProcessor(db)
        result = processor.submit_and_process(claim_data)
        logger.info(
            "Kafka-ingested claim %s → %s",
            result.claim_id,
            result.status,
        )
    except Exception as e:
        logger.exception("Failed to process Kafka-ingested claim: %s", e)
    finally:
        db.close()


async def _consume_loop() -> None:
    """Main consumer loop — runs until cancelled."""
    global _consumer
    try:
        from aiokafka import AIOKafkaConsumer
    except ImportError:
        logger.warning("aiokafka not installed — Kafka consumer disabled")
        return

    _consumer = AIOKafkaConsumer(
        "claims.ingest",
        bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id=settings.kafka_group_id,
        auto_offset_reset=settings.kafka_auto_offset_reset,
        enable_auto_commit=True,
    )

    await _consumer.start()
    logger.info(
        "Kafka consumer started (topic=claims.ingest, group=%s)",
        settings.kafka_group_id,
    )

    try:
        async for msg in _consumer:
            await _process_message(msg.value)
    except asyncio.CancelledError:
        logger.info("Kafka consumer loop cancelled")
    except Exception as e:
        logger.exception("Kafka consumer error: %s", e)
    finally:
        await _consumer.stop()
        logger.info("Kafka consumer stopped")


async def start_consumer() -> None:
    """Start the Kafka consumer as a background asyncio task. No-op if Kafka disabled."""
    global _consumer_task
    if not settings.kafka_enabled:
        return

    _consumer_task = asyncio.create_task(_consume_loop())
    logger.info("Kafka consumer task created")


async def stop_consumer() -> None:
    """Cancel and await the consumer background task."""
    global _consumer_task
    if _consumer_task and not _consumer_task.done():
        _consumer_task.cancel()
        try:
            await _consumer_task
        except asyncio.CancelledError:
            pass
        logger.info("Kafka consumer task stopped")
