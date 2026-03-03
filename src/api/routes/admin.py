"""Administration API routes - queue management and audit."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.user import User, WorkQueueItem
from src.services.audit_service import AuditService
from src.services.queue_manager import QueueManager

router = APIRouter(prefix="/admin", tags=["Administration"])


class QueueAssignBody(BaseModel):
    """Request body for assigning a queue item."""

    user_id: str


class QueueCompleteBody(BaseModel):
    """Request body for completing a queue item."""

    resolution: str
    notes: str | None = None


class QueueEscalateBody(BaseModel):
    """Request body for escalating a queue item."""

    reason: str


@router.get("/users")
def list_users(db: Session = Depends(get_db)):
    """List all users with roles and performance metrics."""
    users = db.query(User).order_by(User.role, User.username).all()
    return {
        "count": len(users),
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "full_name": f"{u.first_name} {u.last_name}",
                "email": u.email,
                "role": u.role,
                "department": u.department,
                "specialty": u.specialties,
                "claim_authority_limit": u.max_claim_authority,
                "is_active": u.is_active,
                "is_online": u.is_online,
                "current_queue_count": u.current_queue_depth,
                "total_claims_processed": u.total_claims_processed,
                "accuracy_rate": u.accuracy_rate,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u in users
        ],
    }


@router.get("/queue/stats")
def get_queue_stats(db: Session = Depends(get_db)):
    """Queue statistics."""
    try:
        mgr = QueueManager(db)
        stats = mgr.get_queue_stats()
        return {
            "total_items": stats.total_items,
            "queued": stats.queued,
            "assigned": stats.assigned,
            "in_progress": stats.in_progress,
            "completed": stats.completed,
            "overdue": stats.overdue,
            "avg_wait_minutes": stats.avg_wait_minutes,
            "avg_handle_minutes": stats.avg_handle_minutes,
            "items_by_type": stats.items_by_type,
            "items_by_priority": stats.items_by_priority,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/queue/items")
def list_queue_items(
    status: str | None = None,
    user_id: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List queue items with optional status and user_id filters."""
    try:
        query = db.query(WorkQueueItem)
        if status:
            query = query.filter(WorkQueueItem.status == status)
        if user_id:
            query = query.filter(WorkQueueItem.assigned_to == user_id)
        items = (
            query.order_by(WorkQueueItem.priority.asc(), WorkQueueItem.sla_deadline.asc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return {
            "count": len(items),
            "items": [
                {
                    "id": i.id,
                    "claim_id": i.claim_id,
                    "queue_type": i.queue_type,
                    "status": i.status,
                    "assigned_to": i.assigned_to,
                    "priority": i.priority,
                    "sla_deadline": i.sla_deadline.isoformat() if i.sla_deadline else None,
                    "is_overdue": i.is_overdue,
                }
                for i in items
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/queue/{item_id}/assign")
def assign_queue_item(
    item_id: int,
    body: QueueAssignBody,
    db: Session = Depends(get_db),
):
    """Assign a queue item to a user."""
    try:
        mgr = QueueManager(db)
        success = mgr.reassign(item_id, body.user_id, "Assigned via API")
        if not success:
            item = db.query(WorkQueueItem).filter(WorkQueueItem.id == item_id).first()
            if not item:
                raise HTTPException(status_code=404, detail=f"Queue item {item_id} not found")
            raise HTTPException(
                status_code=400,
                detail=f"Cannot assign item {item_id} to user {body.user_id}",
            )
        return {"item_id": item_id, "assigned_to": body.user_id, "message": "Item assigned"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/queue/{item_id}/complete")
def complete_queue_item(
    item_id: int,
    body: QueueCompleteBody,
    db: Session = Depends(get_db),
):
    """Complete a queue item."""
    try:
        mgr = QueueManager(db)
        success = mgr.complete_item(item_id, body.resolution, body.notes)
        if not success:
            item = db.query(WorkQueueItem).filter(WorkQueueItem.id == item_id).first()
            if not item:
                raise HTTPException(status_code=404, detail=f"Queue item {item_id} not found")
            raise HTTPException(status_code=400, detail=f"Cannot complete item {item_id}")
        return {"item_id": item_id, "resolution": body.resolution, "message": "Item completed"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/queue/{item_id}/escalate")
def escalate_queue_item(
    item_id: int,
    body: QueueEscalateBody,
    db: Session = Depends(get_db),
):
    """Escalate a queue item."""
    try:
        mgr = QueueManager(db)
        success = mgr.escalate(item_id, body.reason)
        if not success:
            item = db.query(WorkQueueItem).filter(WorkQueueItem.id == item_id).first()
            if not item:
                raise HTTPException(status_code=404, detail=f"Queue item {item_id} not found")
            raise HTTPException(status_code=400, detail=f"Cannot escalate item {item_id}")
        return {"item_id": item_id, "message": "Item escalated"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/queue/rebalance")
def rebalance_queues(db: Session = Depends(get_db)):
    """Rebalance queues by redistributing items from overloaded adjusters."""
    try:
        mgr = QueueManager(db)
        count = mgr.rebalance_queues()
        return {"rebalanced_count": count, "message": f"Rebalanced {count} items"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


def _parse_datetime(val: str | None) -> datetime | None:
    """Parse optional datetime string."""
    if not val:
        return None
    try:
        return datetime.fromisoformat(val.replace("Z", "+00:00"))
    except ValueError:
        return None


@router.get("/audit")
def query_audit_logs(
    date_from: str | None = None,
    date_to: str | None = None,
    actor_id: str | None = None,
    event_type: str | None = None,
    resource_type: str | None = None,
    limit: int = Query(1000, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    """Query audit logs with filters."""
    try:
        start_date = _parse_datetime(date_from)
        end_date = _parse_datetime(date_to)
        if date_from and not start_date:
            raise HTTPException(status_code=400, detail="Invalid date_from format")
        if date_to and not end_date:
            raise HTTPException(status_code=400, detail="Invalid date_to format")

        svc = AuditService(db)
        logs = svc.query_audit_log(
            event_type=event_type,
            actor_id=actor_id,
            resource_type=resource_type,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
        )
        return {
            "count": len(logs),
            "logs": [
                {
                    "id": log.id,
                    "timestamp": log.timestamp.isoformat() if log.timestamp else None,
                    "event_type": log.event_type,
                    "actor_id": log.actor_id,
                    "action": log.action,
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "description": log.description,
                }
                for log in logs
            ],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/audit/phi/{member_id}")
def get_phi_access_report(
    member_id: str,
    date_from: str | None = None,
    date_to: str | None = None,
    db: Session = Depends(get_db),
):
    """PHI access report for a member."""
    try:
        start_date = _parse_datetime(date_from)
        end_date = _parse_datetime(date_to)
        svc = AuditService(db)
        report = svc.get_phi_access_report(
            member_id=member_id,
            start_date=start_date,
            end_date=end_date,
        )
        return {
            "member_id": report.member_id,
            "access_count": report.access_count,
            "unique_actors": list(report.unique_actors),
            "accesses": [
                {
                    "timestamp": r.timestamp.isoformat() if r.timestamp else None,
                    "actor_id": r.actor_id,
                    "actor_role": r.actor_role,
                    "action": r.action,
                    "resource_type": r.resource_type,
                    "resource_id": r.resource_id,
                }
                for r in report.accesses
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
