"""Integration test verifying cryptographic audit hash chain integrity and tamper detection."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from mg_db.models import AuditLogDB, Base
from mg_db.repositories import AuditRepository


@pytest.fixture
def in_memory_db():
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def test_audit_hash_chain_valid_sequence(in_memory_db):
    session = in_memory_db
    
    # Append 3 entries
    AuditRepository.append_sync(session, "INGESTION", "v1", "INGEST_DONE", {"count": 100})
    AuditRepository.append_sync(session, "MODEL", "lgbm-1", "TRAIN_DONE", {"f1": 0.95})
    AuditRepository.append_sync(session, "OPERATOR_ACTION", "act-1", "OPERATOR_ACT", {"reason": "safe"})
    session.commit()

    # Verify chain
    result = AuditRepository.verify_chain_sync(session)
    assert result["valid"] is True
    assert result["total_records"] == 3
    assert result["status"] == "VERIFIED_VALID"


def test_audit_hash_chain_detects_tampered_payload(in_memory_db):
    """Section 16.2.6: Modifying a stored audit row is detected by verification."""
    session = in_memory_db
    
    AuditRepository.append_sync(session, "INGESTION", "v1", "INGEST_DONE", {"count": 100})
    AuditRepository.append_sync(session, "MODEL", "lgbm-1", "TRAIN_DONE", {"f1": 0.95})
    AuditRepository.append_sync(session, "OPERATOR_ACTION", "act-1", "OPERATOR_ACT", {"reason": "safe"})
    session.commit()

    # Attacker tampers with row #2 payload directly in DB
    tampered_row = session.query(AuditLogDB).filter_by(id=2).first()
    tampered_row.payload = {"f1": 0.10, "TAMPERED": True}
    session.commit()

    # Re-verify
    result = AuditRepository.verify_chain_sync(session)
    assert result["valid"] is False
    assert result["broken_at_id"] == 2
    assert "Tampered" in result["reason"]
