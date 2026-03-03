"""
Work queue management for pended claims.
Manages assignment, SLA tracking, and round-robin distribution to adjusters.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from src.models.claim import Claim
from src.models.user import User, WorkQueueItem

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

# Priority: 1=highest (>$50K claims, expedited appeals), 5=default, 10=lowest
PRIORITY_HIGH = 1
PRIORITY_DEFAULT = 5
PRIORITY_LOW = 10

# SLA hours by queue type
SLA_HOURS = {
    "fraud_review": 4,
    "appeal": 24,
    "pend_review": 48,
    "qa_sample": 72,
}


@dataclass
class QueueStats:
    """Statistics for the work queue."""

    total_items: int
    queued: int
    assigned: int
    in_progress: int
    completed: int
    overdue: int
    avg_wait_minutes: float
    avg_handle_minutes: float
    items_by_type: dict[str, int]
    items_by_priority: dict[int, int]


@dataclass
class AssignmentResult:
    """Result of assigning a queue item to a user."""

    success: bool
    queue_item_id: int | None
    assigned_to: str | None
    reason: str


class QueueManager:
    """Manages work queue for pended claims with assignment and SLA tracking."""

    def __init__(self, db: Session):
        self.db = db

    def _get_sla_hours(self, queue_type: str) -> int:
        """Get SLA hours for queue type, default 24 if not specified."""
        return SLA_HOURS.get(queue_type, 24)

    def enqueue(
        self,
        claim_id: str,
        queue_type: str,
        pend_reason: str,
        priority: int = PRIORITY_DEFAULT,
        sla_hours: int | None = None,
    ) -> WorkQueueItem | None:
        """Add a claim to the work queue."""
        try:
            claim = self.db.query(Claim).filter(Claim.id == claim_id).first()
            if not claim:
                logger.warning("Claim %s not found for enqueue", claim_id)
                return None

            hours = sla_hours or self._get_sla_hours(queue_type)
            sla_deadline = datetime.utcnow() + timedelta(hours=hours)

            item = WorkQueueItem(
                claim_id=claim_id,
                queue_type=queue_type,
                pend_reason=pend_reason,
                priority=priority,
                sla_hours=hours,
                sla_deadline=sla_deadline,
                member_id=claim.member_id,
                provider_npi=claim.provider_npi,
                claim_amount=claim.total_charge_amount,
                status="queued",
            )
            self.db.add(item)
            self.db.commit()
            self.db.refresh(item)
            logger.info(
                "Enqueued claim %s as %s (priority=%s, sla=%sh)",
                claim_id,
                queue_type,
                priority,
                hours,
            )
            return item
        except Exception as e:
            self.db.rollback()
            logger.exception("Failed to enqueue claim %s: %s", claim_id, e)
            return None

    def assign_next(self, user_id: str) -> AssignmentResult:
        """Assign the highest priority item to the user."""
        try:
            user = self.db.query(User).filter(User.id == user_id).first()
            if not user:
                return AssignmentResult(
                    success=False, queue_item_id=None, assigned_to=None, reason="User not found"
                )
            if not user.has_capacity:
                return AssignmentResult(
                    success=False,
                    queue_item_id=None,
                    assigned_to=user_id,
                    reason="User at max queue capacity",
                )

            # Get highest priority unassigned item (lowest priority number first, then oldest)
            item = (
                self.db.query(WorkQueueItem)
                .filter(
                    WorkQueueItem.status == "queued",
                    WorkQueueItem.assigned_to.is_(None),
                )
                .order_by(WorkQueueItem.priority.asc(), WorkQueueItem.created_at.asc())
                .first()
            )
            if not item:
                return AssignmentResult(
                    success=False,
                    queue_item_id=None,
                    assigned_to=user_id,
                    reason="No items available in queue",
                )

            item.assigned_to = user_id
            item.status = "assigned"
            item.assigned_at = datetime.utcnow()
            user.current_queue_depth += 1
            self.db.commit()
            self.db.refresh(item)
            logger.info("Assigned queue item %s to user %s", item.id, user_id)
            return AssignmentResult(
                success=True,
                queue_item_id=item.id,
                assigned_to=user_id,
                reason="Assigned",
            )
        except Exception as e:
            self.db.rollback()
            logger.exception("Failed to assign next to %s: %s", user_id, e)
            return AssignmentResult(
                success=False, queue_item_id=None, assigned_to=user_id, reason=str(e)
            )

    def auto_assign_all(self) -> int:
        """Round-robin assign all queued items to available adjusters."""
        try:
            adjusters = (
                self.db.query(User)
                .filter(User.is_active == True, User.is_available == True)
                .filter(User.current_queue_depth < User.max_queue_depth)
                .order_by(User.current_queue_depth.asc())
                .all()
            )
            if not adjusters:
                logger.warning("No available adjusters for auto-assign")
                return 0

            queued = (
                self.db.query(WorkQueueItem)
                .filter(
                    WorkQueueItem.status == "queued",
                    WorkQueueItem.assigned_to.is_(None),
                )
                .order_by(WorkQueueItem.priority.asc(), WorkQueueItem.created_at.asc())
                .all()
            )

            assigned_count = 0
            adjuster_idx = 0
            for item in queued:
                while adjuster_idx < len(adjusters):
                    adj = adjusters[adjuster_idx]
                    if adj.current_queue_depth < adj.max_queue_depth:
                        item.assigned_to = adj.id
                        item.status = "assigned"
                        item.assigned_at = datetime.utcnow()
                        adj.current_queue_depth += 1
                        assigned_count += 1
                        adjuster_idx = (adjuster_idx + 1) % len(adjusters)
                        break
                    adjuster_idx += 1
                else:
                    break

            self.db.commit()
            logger.info("Auto-assigned %d items to %d adjusters", assigned_count, len(adjusters))
            return assigned_count
        except Exception as e:
            self.db.rollback()
            logger.exception("Auto-assign failed: %s", e)
            return 0

    def reassign(self, item_id: int, new_user_id: str, reason: str) -> bool:
        """Reassign a queue item to a different user."""
        try:
            item = self.db.query(WorkQueueItem).filter(WorkQueueItem.id == item_id).first()
            if not item:
                logger.warning("Queue item %s not found for reassign", item_id)
                return False

            new_user = self.db.query(User).filter(User.id == new_user_id).first()
            if not new_user or not new_user.has_capacity:
                logger.warning("User %s not available for reassign", new_user_id)
                return False

            old_user_id = item.assigned_to
            if old_user_id:
                old_user = self.db.query(User).filter(User.id == old_user_id).first()
                if old_user:
                    old_user.current_queue_depth = max(0, old_user.current_queue_depth - 1)

            item.assigned_to = new_user_id
            item.status = "assigned"
            item.assigned_at = datetime.utcnow()
            item.resolution_notes = (
                f"[Reassigned: {reason}]" + (item.resolution_notes or "")
            )
            new_user.current_queue_depth += 1
            self.db.commit()
            logger.info(
                "Reassigned item %s from %s to %s: %s",
                item_id,
                old_user_id,
                new_user_id,
                reason,
            )
            return True
        except Exception as e:
            self.db.rollback()
            logger.exception("Reassign failed for item %s: %s", item_id, e)
            return False

    def complete_item(self, item_id: int, resolution: str, notes: str | None = None) -> bool:
        """Mark a queue item as completed."""
        try:
            item = self.db.query(WorkQueueItem).filter(WorkQueueItem.id == item_id).first()
            if not item:
                logger.warning("Queue item %s not found for complete", item_id)
                return False

            item.status = "completed"
            item.completed_at = datetime.utcnow()
            item.resolution = resolution
            item.resolution_notes = notes

            if item.assigned_to:
                user = self.db.query(User).filter(User.id == item.assigned_to).first()
                if user:
                    user.current_queue_depth = max(0, user.current_queue_depth - 1)
                    user.total_claims_processed += 1
                    user.claims_processed_today += 1
                    if item.started_at and item.completed_at:
                        handle_sec = (item.completed_at - item.started_at).total_seconds()
                        user.avg_handle_time_seconds = (
                            user.avg_handle_time_seconds * (user.total_claims_processed - 1)
                            + handle_sec
                        ) / user.total_claims_processed

            self.db.commit()
            logger.info("Completed queue item %s: %s", item_id, resolution)
            return True
        except Exception as e:
            self.db.rollback()
            logger.exception("Complete failed for item %s: %s", item_id, e)
            return False

    def escalate(self, item_id: int, reason: str) -> bool:
        """Escalate a queue item (e.g., to supervisor)."""
        try:
            item = self.db.query(WorkQueueItem).filter(WorkQueueItem.id == item_id).first()
            if not item:
                logger.warning("Queue item %s not found for escalate", item_id)
                return False

            item.status = "escalated"
            item.escalation_reason = reason
            item.escalated_from = item.assigned_to
            item.assigned_to = None
            item.assigned_at = None

            if item.escalated_from:
                user = self.db.query(User).filter(User.id == item.escalated_from).first()
                if user:
                    user.current_queue_depth = max(0, user.current_queue_depth - 1)

            self.db.commit()
            logger.info("Escalated queue item %s: %s", item_id, reason)
            return True
        except Exception as e:
            self.db.rollback()
            logger.exception("Escalate failed for item %s: %s", item_id, e)
            return False

    def get_user_queue(self, user_id: str) -> list[WorkQueueItem]:
        """Get all queue items assigned to a user."""
        return (
            self.db.query(WorkQueueItem)
            .filter(
                WorkQueueItem.assigned_to == user_id,
                WorkQueueItem.status.in_(["assigned", "in_progress"]),
            )
            .order_by(WorkQueueItem.priority.asc(), WorkQueueItem.sla_deadline.asc())
            .all()
        )

    def get_queue_stats(self) -> QueueStats:
        """Get aggregate statistics for the work queue."""
        items = self.db.query(WorkQueueItem).all()

        total = len(items)
        queued = sum(1 for i in items if i.status == "queued")
        assigned = sum(1 for i in items if i.status == "assigned")
        in_progress = sum(1 for i in items if i.status == "in_progress")
        completed = sum(1 for i in items if i.status == "completed")
        overdue = sum(1 for i in items if i.is_overdue)

        wait_times = []
        handle_times = []
        for i in items:
            if i.assigned_at:
                wait_times.append((i.assigned_at - i.created_at).total_seconds() / 60)
            elif i.status not in ("completed",):
                wait_times.append(
                    (datetime.utcnow() - i.created_at).total_seconds() / 60
                )
            if i.started_at and i.completed_at:
                handle_times.append(
                    (i.completed_at - i.started_at).total_seconds() / 60
                )

        avg_wait = sum(wait_times) / len(wait_times) if wait_times else 0.0
        avg_handle = sum(handle_times) / len(handle_times) if handle_times else 0.0

        items_by_type: dict[str, int] = {}
        for i in items:
            if i.status not in ("completed",):
                items_by_type[i.queue_type] = items_by_type.get(i.queue_type, 0) + 1

        items_by_priority: dict[int, int] = {}
        for i in items:
            if i.status not in ("completed",):
                items_by_priority[i.priority] = items_by_priority.get(i.priority, 0) + 1

        return QueueStats(
            total_items=total,
            queued=queued,
            assigned=assigned,
            in_progress=in_progress,
            completed=completed,
            overdue=overdue,
            avg_wait_minutes=avg_wait,
            avg_handle_minutes=avg_handle,
            items_by_type=items_by_type,
            items_by_priority=items_by_priority,
        )

    def get_overdue_items(self) -> list[WorkQueueItem]:
        """Get all queue items past their SLA deadline."""
        now = datetime.utcnow()
        return (
            self.db.query(WorkQueueItem)
            .filter(
                WorkQueueItem.status.in_(["queued", "assigned", "in_progress"]),
                WorkQueueItem.sla_deadline < now,
            )
            .order_by(WorkQueueItem.sla_deadline.asc())
            .all()
        )

    def check_sla_breaches(self) -> list[WorkQueueItem]:
        """Check for SLA breaches/warnings and publish Kafka events.
        - `sla_breach` when deadline has passed
        - `sla_warning` when less than 1 hour remains
        """
        from src.schemas.kafka_events import SLABreachEvent
        from src.services.kafka_producer import publish_sla_breach

        now = datetime.utcnow()
        warning_cutoff = now + timedelta(hours=1)

        at_risk = (
            self.db.query(WorkQueueItem)
            .filter(
                WorkQueueItem.status.in_(["queued", "assigned", "in_progress"]),
                WorkQueueItem.sla_deadline <= warning_cutoff,
            )
            .order_by(WorkQueueItem.sla_deadline.asc())
            .all()
        )

        for item in at_risk:
            hours_remaining = (item.sla_deadline - now).total_seconds() / 3600
            event_type = "sla_breach" if hours_remaining <= 0 else "sla_warning"

            event = SLABreachEvent(
                event_type=event_type,
                claim_id=item.claim_id,
                queue_item_id=item.id,
                queue_type=item.queue_type,
                assigned_to=item.assigned_to,
                sla_deadline=item.sla_deadline,
                hours_remaining=round(hours_remaining, 2),
                priority=item.priority,
            )
            _fire_kafka(publish_sla_breach(event))

        if at_risk:
            logger.info(
                "Published %d SLA breach/warning events", len(at_risk)
            )
        return at_risk

    def rebalance_queues(self) -> int:
        """Redistribute items from overloaded adjusters to those with capacity."""
        try:
            stats = self.db.query(
                WorkQueueItem.assigned_to,
                func.count(WorkQueueItem.id).label("count"),
            ).filter(
                WorkQueueItem.assigned_to.isnot(None),
                WorkQueueItem.status.in_(["assigned", "in_progress"]),
            ).group_by(WorkQueueItem.assigned_to).all()

            user_counts = {uid: cnt for uid, cnt in stats}
            if not user_counts:
                return 0

            avg_load = sum(user_counts.values()) / len(user_counts)
            overloaded = [u for u, c in user_counts.items() if c > avg_load + 1]
            underloaded = [u for u, c in user_counts.items() if c < avg_load - 0.5]

            if not overloaded or not underloaded:
                return 0

            reassigned = 0
            for ouser in overloaded:
                to_move = int(user_counts.get(ouser, 0) - avg_load)
                if to_move <= 0:
                    continue
                items = (
                    self.db.query(WorkQueueItem)
                    .filter(
                        WorkQueueItem.assigned_to == ouser,
                        WorkQueueItem.status.in_(["assigned", "in_progress"]),
                    )
                    .order_by(WorkQueueItem.priority.asc())
                    .limit(to_move)
                    .all()
                )
                uidx = 0
                for item in items:
                    target = underloaded[uidx % len(underloaded)]
                    target_user = self.db.query(User).filter(User.id == target).first()
                    if target_user and target_user.has_capacity:
                        item.assigned_to = target
                        item.assigned_at = datetime.utcnow()
                        old_user = self.db.query(User).filter(User.id == ouser).first()
                        if old_user:
                            old_user.current_queue_depth = max(
                                0, old_user.current_queue_depth - 1
                            )
                        target_user.current_queue_depth += 1
                        reassigned += 1
                        uidx += 1

            self.db.commit()
            logger.info("Rebalanced %d queue items", reassigned)
            return reassigned
        except Exception as e:
            self.db.rollback()
            logger.exception("Rebalance failed: %s", e)
            return 0
