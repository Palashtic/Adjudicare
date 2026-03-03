"""
Full-text search across all entities.
Searches claims, members, and providers using SQL LIKE (demo implementation).
"""

import logging
from dataclasses import dataclass

from sqlalchemy import or_
from sqlalchemy.orm import Session

from src.models.claim import Claim, ClaimLine
from src.models.member import Member
from src.models.provider import Provider

logger = logging.getLogger(__name__)


@dataclass
class SearchHit:
    """Single search result with entity details and match info."""

    entity_type: str  # claim | member | provider
    entity_id: str
    display_name: str
    match_field: str
    score: float
    preview: dict[str, str | int | float | None]


@dataclass
class SearchResult:
    """Search results with query and hit list."""

    query: str
    total_results: int
    results: list[SearchHit]


class SearchService:
    """Full-text search across claims, members, and providers."""

    def __init__(self, db: Session):
        self.db = db

    def _make_pattern(self, query: str) -> str:
        """Convert query to SQL LIKE pattern."""
        q = query.strip()
        if not q:
            return "%"
        escaped = q.replace("%", "\\%").replace("_", "\\_")
        return f"%{escaped}%"

    def search(
        self,
        query: str,
        entity_types: list[str] | None = None,
        limit: int = 20,
    ) -> SearchResult:
        """Search across all entities (claims, members, providers)."""
        pattern = self._make_pattern(query)
        types = entity_types or ["claim", "member", "provider"]
        results: list[SearchHit] = []

        if "claim" in types:
            results.extend(self._search_claims_internal(query, pattern, limit=limit))

        if "member" in types:
            results.extend(self._search_members_internal(query, pattern, limit=limit))

        if "provider" in types:
            results.extend(self._search_providers_internal(query, pattern, limit=limit))

        # Sort by score descending and limit total
        results.sort(key=lambda h: h.score, reverse=True)
        results = results[:limit]

        logger.debug("Search '%s' returned %d results", query, len(results))
        return SearchResult(
            query=query,
            total_results=len(results),
            results=results,
        )

    def _search_claims_internal(
        self,
        query: str,
        pattern: str,
        limit: int = 20,
    ) -> list[SearchHit]:
        """Internal claim search helper."""
        hits: list[SearchHit] = []
        seen: set[str] = set()
        q_clean = pattern.replace("%", "").replace("\\", "").lower()

        def add_hit(c: Claim, match_field: str, score: float) -> None:
            if c.id in seen:
                return
            seen.add(c.id)
            # Use query for exact-match score boost
            exact = query.strip().lower() in c.id.lower() if query.strip() else False
            hit_score = 1.0 if exact and match_field == "claim_id" else score
            hits.append(
                SearchHit(
                    entity_type="claim",
                    entity_id=c.id,
                    display_name=c.id,
                    match_field=match_field,
                    score=hit_score,
                    preview={
                        "member_id": c.member_id,
                        "provider_npi": c.provider_npi,
                        "status": c.status,
                        "service_date": str(c.service_date),
                        "total_charge": c.total_charge_amount,
                    },
                )
            )

        # Match claim ID
        for c in self.db.query(Claim).filter(Claim.id.ilike(pattern)).limit(limit * 2).all():
            add_hit(c, "claim_id", 1.0 if q_clean in c.id.lower() else 0.8)

        # Match ICD-10 codes
        for c in (
            self.db.query(Claim)
            .filter(
                or_(
                    Claim.primary_icd10.ilike(pattern),
                    Claim.secondary_icd10.ilike(pattern),
                    Claim.tertiary_icd10.ilike(pattern),
                )
            )
            .limit(limit * 2)
            .all()
        ):
            match_field = "icd10"
            add_hit(c, match_field, 0.9)

        # Match CPT via claim lines
        for c in (
            self.db.query(Claim)
            .join(ClaimLine)
            .filter(ClaimLine.cpt_code.ilike(pattern))
            .limit(limit * 2)
            .all()
        ):
            add_hit(c, "cpt_code", 0.85)

        return hits[:limit]

    def search_claims(
        self,
        query: str,
        filters: dict | None = None,
        limit: int = 20,
    ) -> SearchResult:
        """Search claims with optional filters."""
        pattern = self._make_pattern(query)
        hits = self._search_claims_internal(query, pattern, limit=limit)

        if filters:
            filtered: list[SearchHit] = []
            for h in hits:
                preview = h.preview
                match_all = True
                for k, v in filters.items():
                    if preview.get(k) != v:
                        match_all = False
                        break
                if match_all:
                    filtered.append(h)
            hits = filtered

        return SearchResult(query=query, total_results=len(hits), results=hits[:limit])

    def _search_members_internal(
        self,
        query: str,
        pattern: str,
        limit: int = 20,
    ) -> list[SearchHit]:
        """Internal member search helper."""
        hits: list[SearchHit] = []
        q = self.db.query(Member)

        # Match member ID
        for m in q.filter(Member.id.ilike(pattern)).limit(limit).all():
            name = f"{m.first_name} {m.last_name}"
            hits.append(
                SearchHit(
                    entity_type="member",
                    entity_id=m.id,
                    display_name=name,
                    match_field="member_id",
                    score=1.0 if query.lower() in m.id.lower() else 0.8,
                    preview={
                        "first_name": m.first_name,
                        "last_name": m.last_name,
                        "date_of_birth": str(m.date_of_birth),
                        "group_number": m.group_number,
                        "plan_id": m.plan_id,
                    },
                )
            )

        # Match name
        for m in q.filter(
            or_(
                Member.first_name.ilike(pattern),
                Member.last_name.ilike(pattern),
            )
        ).limit(limit).all():
            name = f"{m.first_name} {m.last_name}"
            if any(h.entity_id == m.id for h in hits):
                continue
            hits.append(
                SearchHit(
                    entity_type="member",
                    entity_id=m.id,
                    display_name=name,
                    match_field="name",
                    score=0.9,
                    preview={
                        "first_name": m.first_name,
                        "last_name": m.last_name,
                        "date_of_birth": str(m.date_of_birth),
                        "group_number": m.group_number,
                        "plan_id": m.plan_id,
                    },
                )
            )

        # Match group number
        for m in q.filter(Member.group_number.ilike(pattern)).limit(limit).all():
            name = f"{m.first_name} {m.last_name}"
            if any(h.entity_id == m.id for h in hits):
                continue
            hits.append(
                SearchHit(
                    entity_type="member",
                    entity_id=m.id,
                    display_name=name,
                    match_field="group_number",
                    score=0.85,
                    preview={
                        "first_name": m.first_name,
                        "last_name": m.last_name,
                        "group_number": m.group_number,
                        "plan_id": m.plan_id,
                    },
                )
            )

        return hits[:limit]

    def search_members(self, query: str, limit: int = 20) -> SearchResult:
        """Search members by name, ID, or group number."""
        pattern = self._make_pattern(query)
        hits = self._search_members_internal(query, pattern, limit=limit)
        return SearchResult(query=query, total_results=len(hits), results=hits[:limit])

    def _search_providers_internal(
        self,
        query: str,
        pattern: str,
        limit: int = 20,
    ) -> list[SearchHit]:
        """Internal provider search helper."""
        hits: list[SearchHit] = []

        # Match NPI
        for p in self.db.query(Provider).filter(Provider.npi.ilike(pattern)).limit(limit).all():
            name = p.organization_name or f"{p.first_name or ''} {p.last_name or ''}".strip() or p.npi
            hits.append(
                SearchHit(
                    entity_type="provider",
                    entity_id=p.npi,
                    display_name=name,
                    match_field="npi",
                    score=1.0 if query in p.npi else 0.8,
                    preview={
                        "npi": p.npi,
                        "organization_name": p.organization_name,
                        "first_name": p.first_name,
                        "last_name": p.last_name,
                        "provider_type": p.provider_type,
                    },
                )
            )

        # Match name
        for p in self.db.query(Provider).filter(
            or_(
                Provider.first_name.ilike(pattern),
                Provider.last_name.ilike(pattern),
                Provider.organization_name.ilike(pattern),
            )
        ).limit(limit).all():
            name = p.organization_name or f"{p.first_name or ''} {p.last_name or ''}".strip() or p.npi
            if any(h.entity_id == p.npi for h in hits):
                continue
            hits.append(
                SearchHit(
                    entity_type="provider",
                    entity_id=p.npi,
                    display_name=name,
                    match_field="name",
                    score=0.9,
                    preview={
                        "npi": p.npi,
                        "organization_name": p.organization_name,
                        "first_name": p.first_name,
                        "last_name": p.last_name,
                        "provider_type": p.provider_type,
                    },
                )
            )

        return hits[:limit]

    def search_providers(self, query: str, limit: int = 20) -> SearchResult:
        """Search providers by name or NPI."""
        pattern = self._make_pattern(query)
        hits = self._search_providers_internal(query, pattern, limit=limit)
        return SearchResult(query=query, total_results=len(hits), results=hits[:limit])
