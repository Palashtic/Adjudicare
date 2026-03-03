"""Search API routes - global and entity-specific search."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.services.search_service import SearchService

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("/")
def global_search(
    query: str = Query(..., min_length=1),
    entity_types: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Global search across claims, members, and providers. entity_types: comma-separated (claim,member,provider)."""
    try:
        types_list = None
        if entity_types:
            types_list = [t.strip().lower() for t in entity_types.split(",") if t.strip()]
            valid = {"claim", "member", "provider"}
            invalid = set(types_list) - valid
            if invalid:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid entity_types: {invalid}. Use claim, member, provider.",
                )
        svc = SearchService(db)
        result = svc.search(
            query=query.strip(),
            entity_types=types_list,
            limit=limit,
        )
        return {
            "query": result.query,
            "total_results": result.total_results,
            "results": [
                {
                    "entity_type": h.entity_type,
                    "entity_id": h.entity_id,
                    "display_name": h.display_name,
                    "match_field": h.match_field,
                    "score": h.score,
                    "preview": h.preview,
                }
                for h in result.results
            ],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/claims")
def search_claims(
    query: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Search claims only."""
    try:
        svc = SearchService(db)
        result = svc.search_claims(query=query.strip(), limit=limit)
        return {
            "query": result.query,
            "total_results": result.total_results,
            "results": [
                {
                    "entity_type": h.entity_type,
                    "entity_id": h.entity_id,
                    "display_name": h.display_name,
                    "match_field": h.match_field,
                    "score": h.score,
                    "preview": h.preview,
                }
                for h in result.results
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/members")
def search_members(
    query: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Search members only."""
    try:
        svc = SearchService(db)
        result = svc.search_members(query=query.strip(), limit=limit)
        return {
            "query": result.query,
            "total_results": result.total_results,
            "results": [
                {
                    "entity_type": h.entity_type,
                    "entity_id": h.entity_id,
                    "display_name": h.display_name,
                    "match_field": h.match_field,
                    "score": h.score,
                    "preview": h.preview,
                }
                for h in result.results
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/providers")
def search_providers(
    query: str = Query(..., min_length=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Search providers only."""
    try:
        svc = SearchService(db)
        result = svc.search_providers(query=query.strip(), limit=limit)
        return {
            "query": result.query,
            "total_results": result.total_results,
            "results": [
                {
                    "entity_type": h.entity_type,
                    "entity_id": h.entity_id,
                    "display_name": h.display_name,
                    "match_field": h.match_field,
                    "score": h.score,
                    "preview": h.preview,
                }
                for h in result.results
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
