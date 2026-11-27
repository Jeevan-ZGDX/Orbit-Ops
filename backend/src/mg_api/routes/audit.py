"""FastAPI routes for cryptographic audit log queries and verification."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from mg_api.schemas import AuditListResponse, AuditRecordItem
from mg_db.models import AuditLogDB
from mg_db.repositories import AuditRepository
from mg_db.session import get_async_db

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


@router.get("", response_model=AuditListResponse)
async def get_audit_trail(
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_async_db),
):
    """List append-only audit trail records with real-time SHA-256 chain verification."""
    stmt = select(AuditLogDB).order_by(desc(AuditLogDB.id)).limit(limit)
    res = await db.execute(stmt)
    records = res.scalars().all()

    verification_status = await AuditRepository.verify_chain(db)

    items = [
        AuditRecordItem(
            id=r.id,
            entity=r.entity,
            entity_id=r.entity_id,
            event_type=r.event_type,
            payload=r.payload,
            prev_hash=r.prev_hash,
            hash=r.hash,
            created_at=r.created_at,
        )
        for r in records
    ]

    return AuditListResponse(
        records=items,
        chain_verification=verification_status,
    )
