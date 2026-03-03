"""
HIPAA-compliant audit logging for claims adjudication engine.
Lightweight, immutable audit trail for PHI access, claim actions, and config changes.
Publishes to Kafka `claims.audit` topic when Kafka is enabled.
"""

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session

from src.models.audit import AuditLog, ConfigChangeLog

logger = logging.getLogger(__name__)


def _fire_kafka(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(coro)
        else:
            loop.run_until_complete(coro)
    except RuntimeError:
        pass


@dataclass
class PHIAccessRecord:
    """Single PHI access event with timestamp and actor details."""

    timestamp: datetime
    actor_id: str
    actor_role: str
    action: str
    resource_type: str
    resource_id: str | None


@dataclass
class PHIAccessReport:
    """Report of PHI access for a member."""

    member_id: str
    access_count: int
    unique_actors: set[str]
    accesses: list[PHIAccessRecord]


class AuditService:
    """HIPAA-compliant audit logging with minimal overhead."""

    def __init__(self, db: Session):
        self.db = db

    def log_event(
        self,
        event_type: str,
        actor_id: str,
        actor_role: str,
        action: str,
        resource_type: str,
        description: str,
        resource_id: str | None = None,
        detail: dict | None = None,
        actor_ip: str | None = None,
        actor_user_agent: str | None = None,
        request_id: str | None = None,
        session_id: str | None = None,
        success: bool = True,
        error_message: str | None = None,
    ) -> AuditLog:
        """Generic audit event logging."""
        audit = AuditLog(
            event_type=event_type,
            actor_id=actor_id,
            actor_role=actor_role,
            actor_ip=actor_ip,
            actor_user_agent=actor_user_agent,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            description=description,
            detail=json.dumps(detail) if detail else None,
            phi_accessed=False,
            request_id=request_id,
            session_id=session_id,
            success=success,
            error_message=error_message,
        )
        self.db.add(audit)
        self.db.flush()
        logger.debug("Audit: %s %s %s", event_type, action, resource_type)

        self._publish_to_kafka(
            event_type=event_type,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            description=description,
        )

        return audit

    def log_phi_access(
        self,
        actor_id: str,
        actor_role: str,
        action: str,
        resource_type: str,
        resource_id: str,
        description: str,
        member_id: str | None = None,
        actor_ip: str | None = None,
        break_glass: bool = False,
        break_glass_reason: str | None = None,
    ) -> AuditLog:
        """Log PHI (Protected Health Information) access for HIPAA compliance."""
        desc = f"PHI access: {description}"
        if member_id:
            desc = f"Member {member_id} - {desc}"
        audit = AuditLog(
            event_type="phi_access",
            actor_id=actor_id,
            actor_role=actor_role,
            actor_ip=actor_ip,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            description=desc,
            phi_accessed=True,
            break_glass=break_glass,
            break_glass_reason=break_glass_reason,
        )
        self.db.add(audit)
        self.db.flush()
        logger.info("PHI access: %s by %s for %s", action, actor_id, resource_type)

        self._publish_to_kafka(
            event_type="phi_access",
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            description=desc,
            phi_accessed=True,
            break_glass=break_glass,
        )

        return audit

    def log_claim_action(
        self,
        actor_id: str,
        actor_role: str,
        action: str,
        claim_id: str,
        description: str,
        detail: dict | None = None,
    ) -> AuditLog:
        """Log claim-related action (view, approve, deny, etc.)."""
        return self.log_event(
            event_type="claim_action",
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            resource_type="claim",
            resource_id=claim_id,
            description=description,
            detail=detail,
        )

    def log_config_change(
        self,
        config_type: str,
        config_id: str,
        changed_by: str,
        after_value: str | dict,
        before_value: str | dict | None = None,
        change_reason: str | None = None,
        change_ticket: str | None = None,
        effective_date: datetime | None = None,
    ) -> ConfigChangeLog:
        """Log configuration change with before/after snapshots."""
        after_str = json.dumps(after_value) if isinstance(after_value, dict) else after_value
        before_str = (
            json.dumps(before_value) if isinstance(before_value, dict) else before_value
        ) if before_value else None

        config_log = ConfigChangeLog(
            config_type=config_type,
            config_id=config_id,
            changed_by=changed_by,
            before_value=before_str,
            after_value=after_str,
            change_reason=change_reason,
            change_ticket=change_ticket,
            effective_date=effective_date,
        )
        self.db.add(config_log)
        self.db.flush()
        logger.info("Config change: %s %s by %s", config_type, config_id, changed_by)

        self._publish_to_kafka(
            event_type="config_change",
            actor_id=changed_by,
            actor_role="admin",
            action="config_change",
            resource_type=config_type,
            resource_id=config_id,
            description=f"Config {config_type}/{config_id} changed by {changed_by}",
        )

        return config_log

    def _publish_to_kafka(
        self,
        event_type: str,
        actor_id: str,
        actor_role: str,
        action: str,
        resource_type: str,
        description: str,
        resource_id: str | None = None,
        phi_accessed: bool = False,
        break_glass: bool = False,
    ) -> None:
        """Publish audit event to Kafka topic alongside DB insert."""
        from src.schemas.kafka_events import AuditKafkaEvent
        from src.services.kafka_producer import publish_audit_event

        event = AuditKafkaEvent(
            event_type=event_type,
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            description=description,
            phi_accessed=phi_accessed,
            break_glass=break_glass,
        )
        _fire_kafka(publish_audit_event(event))

    def log_login(
        self,
        actor_id: str,
        actor_role: str,
        success: bool = True,
        actor_ip: str | None = None,
        error_message: str | None = None,
    ) -> AuditLog:
        """Log login attempt."""
        return self.log_event(
            event_type="login",
            actor_id=actor_id,
            actor_role=actor_role,
            action="login",
            resource_type="auth",
            resource_id=None,
            description="Login attempt",
            actor_ip=actor_ip,
            success=success,
            error_message=error_message,
        )

    def log_export(
        self,
        actor_id: str,
        actor_role: str,
        resource_type: str,
        description: str,
        record_count: int | None = None,
    ) -> AuditLog:
        """Log data export for compliance."""
        desc = description
        if record_count is not None:
            desc = f"{description} ({record_count} records)"
        return self.log_event(
            event_type="export",
            actor_id=actor_id,
            actor_role=actor_role,
            action="export",
            resource_type=resource_type,
            description=desc,
        )

    def query_audit_log(
        self,
        event_type: str | None = None,
        actor_id: str | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        limit: int = 1000,
    ) -> list[AuditLog]:
        """Query audit logs with filters."""
        query = self.db.query(AuditLog)
        if event_type:
            query = query.filter(AuditLog.event_type == event_type)
        if actor_id:
            query = query.filter(AuditLog.actor_id == actor_id)
        if resource_type:
            query = query.filter(AuditLog.resource_type == resource_type)
        if resource_id:
            query = query.filter(AuditLog.resource_id == resource_id)
        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)
        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)
        return list(query.order_by(AuditLog.timestamp.desc()).limit(limit).all())

    def get_phi_access_report(
        self,
        member_id: str,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> PHIAccessReport:
        """Get report of who accessed a member's PHI and when."""
        query = (
            self.db.query(AuditLog)
            .filter(AuditLog.phi_accessed == True)
            .filter(
                (AuditLog.resource_id == member_id)
                | (AuditLog.description.contains(member_id))
            )
        )
        if start_date:
            query = query.filter(AuditLog.timestamp >= start_date)
        if end_date:
            query = query.filter(AuditLog.timestamp <= end_date)
        logs = query.order_by(AuditLog.timestamp.desc()).all()

        accesses: list[PHIAccessRecord] = []
        unique_actors: set[str] = set()
        for log in logs:
            unique_actors.add(log.actor_id)
            accesses.append(
                PHIAccessRecord(
                    timestamp=log.timestamp,
                    actor_id=log.actor_id,
                    actor_role=log.actor_role,
                    action=log.action,
                    resource_type=log.resource_type,
                    resource_id=log.resource_id,
                )
            )

        return PHIAccessReport(
            member_id=member_id,
            access_count=len(accesses),
            unique_actors=unique_actors,
            accesses=accesses,
        )
