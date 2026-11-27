"""Database repositories and hash-chained audit ledger operations."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from mg_db.models import (
    AuditLogDB,
    compute_audit_hash,
)

GENESIS_HASH = "0" * 64


class AuditRepository:
    """Manages append-only, SHA-256 hash-chained tamper-evident audit records."""

    @staticmethod
    async def append(
        session: AsyncSession,
        entity: str,
        entity_id: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> AuditLogDB:
        # Get latest audit entry
        stmt = select(AuditLogDB).order_by(desc(AuditLogDB.id)).limit(1)
        result = await session.execute(stmt)
        latest = result.scalar_one_or_none()

        prev_hash = latest.hash if latest is not None else GENESIS_HASH
        now_dt = datetime.now(UTC)
        row_hash = compute_audit_hash(prev_hash, payload, now_dt)

        entry = AuditLogDB(
            entity=entity,
            entity_id=entity_id,
            event_type=event_type,
            payload=payload,
            prev_hash=prev_hash,
            hash=row_hash,
            created_at=now_dt,
        )
        session.add(entry)
        await session.flush()
        return entry

    @staticmethod
    def append_sync(
        session: Session,
        entity: str,
        entity_id: str,
        event_type: str,
        payload: dict[str, Any],
    ) -> AuditLogDB:
        latest = session.query(AuditLogDB).order_by(desc(AuditLogDB.id)).first()
        prev_hash = latest.hash if latest is not None else GENESIS_HASH
        now_dt = datetime.now(UTC)
        row_hash = compute_audit_hash(prev_hash, payload, now_dt)

        entry = AuditLogDB(
            entity=entity,
            entity_id=entity_id,
            event_type=event_type,
            payload=payload,
            prev_hash=prev_hash,
            hash=row_hash,
            created_at=now_dt,
        )
        session.add(entry)
        session.flush()
        return entry

    @staticmethod
    async def verify_chain(session: AsyncSession) -> dict[str, Any]:
        """Verify the integrity of the audit log hash chain."""
        stmt = select(AuditLogDB).order_by(AuditLogDB.id.asc())
        result = await session.execute(stmt)
        records = result.scalars().all()

        if not records:
            return {"valid": True, "total_records": 0, "status": "VERIFIED_EMPTY"}

        expected_prev = GENESIS_HASH
        for idx, rec in enumerate(records):
            if rec.prev_hash != expected_prev:
                return {
                    "valid": False,
                    "broken_at_id": rec.id,
                    "reason": f"Mismatched prev_hash at record {rec.id}. Expected {expected_prev}, got {rec.prev_hash}",
                    "verified_up_to": idx,
                }

            expected_hash = compute_audit_hash(
                rec.prev_hash,
                rec.payload,
                rec.created_at,
            )
            if rec.hash != expected_hash:
                return {
                    "valid": False,
                    "broken_at_id": rec.id,
                    "reason": f"Tampered payload or hash at record {rec.id}. Expected {expected_hash}, got {rec.hash}",
                    "verified_up_to": idx,
                }
            expected_prev = rec.hash

        return {
            "valid": True,
            "total_records": len(records),
            "status": "VERIFIED_VALID",
            "latest_hash": records[-1].hash,
        }

    @staticmethod
    def verify_chain_sync(session: Session) -> dict[str, Any]:
        """Synchronously verify audit log integrity."""
        records = session.query(AuditLogDB).order_by(AuditLogDB.id.asc()).all()
        if not records:
            return {"valid": True, "total_records": 0, "status": "VERIFIED_EMPTY"}

        expected_prev = GENESIS_HASH
        for idx, rec in enumerate(records):
            if rec.prev_hash != expected_prev:
                return {
                    "valid": False,
                    "broken_at_id": rec.id,
                    "reason": f"Mismatched prev_hash at record {rec.id}",
                    "verified_up_to": idx,
                }
            expected_hash = compute_audit_hash(rec.prev_hash, rec.payload, rec.created_at)
            if rec.hash != expected_hash:
                return {
                    "valid": False,
                    "broken_at_id": rec.id,
                    "reason": f"Tampered record {rec.id}",
                    "verified_up_to": idx,
                }
            expected_prev = rec.hash

        return {
            "valid": True,
            "total_records": len(records),
            "status": "VERIFIED_VALID",
            "latest_hash": records[-1].hash,
        }
