"""SQLAlchemy database models for ManeuverGate."""

import hashlib
import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(UTC)


class DatasetVersionDB(Base):
    __tablename__ = "dataset_versions"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    sha256 = Column(String, nullable=False)
    imported_at = Column(DateTime(timezone=True), default=utc_now)
    source_url = Column(String, nullable=True)
    licence_note = Column(Text, nullable=True)

    events = relationship("EventDB", back_populates="dataset_version")


class EventDB(Base):
    __tablename__ = "events"

    event_id = Column(String, primary_key=True)
    mission_id = Column(String, nullable=False, default="SAT-01")
    object_type = Column(String, nullable=False, default="DEBRIS")
    tca = Column(DateTime(timezone=True), nullable=False)
    dataset_version_id = Column(String, ForeignKey("dataset_versions.id"), nullable=False)

    dataset_version = relationship("DatasetVersionDB", back_populates="events")
    cdms = relationship("CDMDB", back_populates="event", cascade="all, delete-orphan")
    recommendations = relationship("RecommendationDB", back_populates="event")
    actions = relationship("OperatorActionDB", back_populates="event")

    __table_args__ = (
        UniqueConstraint("event_id", "dataset_version_id", name="uq_event_dataset"),
    )


class CDMDB(Base):
    __tablename__ = "cdms"

    cdm_id = Column(String, primary_key=True)
    event_id = Column(String, ForeignKey("events.event_id"), nullable=False)
    creation_time = Column(DateTime(timezone=True), nullable=False)
    time_to_tca = Column(Float, nullable=False)
    miss_distance = Column(Float, nullable=False)
    relative_speed = Column(Float, nullable=False)
    risk = Column(Float, nullable=False)
    payload = Column(JSON, nullable=True)

    event = relationship("EventDB", back_populates="cdms")

    __table_args__ = (
        CheckConstraint("risk <= 0", name="chk_risk_le_zero"),
        CheckConstraint("miss_distance >= 0", name="chk_miss_dist_ge_zero"),
        CheckConstraint("time_to_tca >= 0", name="chk_time_to_tca_ge_zero"),
    )


class ValidationRejectionDB(Base):
    __tablename__ = "rejections"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dataset_version_id = Column(String, ForeignKey("dataset_versions.id"), nullable=True)
    record_ref = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class FeatureSetDB(Base):
    __tablename__ = "feature_sets"

    id = Column(String, primary_key=True)
    dataset_version_id = Column(String, ForeignKey("dataset_versions.id"), nullable=False)
    cutoff_days = Column(Float, nullable=False, default=2.0)
    code_commit = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class EventFeaturesDB(Base):
    __tablename__ = "event_features"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String, ForeignKey("events.event_id"), nullable=False)
    feature_set_id = Column(String, ForeignKey("feature_sets.id"), nullable=False)
    features = Column(JSON, nullable=False)
    final_risk = Column(Float, nullable=False)
    is_dangerous = Column(Integer, nullable=False)


class ModelVersionDB(Base):
    __tablename__ = "model_versions"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    version = Column(String, nullable=False)
    dataset_version_id = Column(String, ForeignKey("dataset_versions.id"), nullable=False)
    code_commit = Column(String, nullable=True)
    metrics = Column(JSON, nullable=True)
    artefact_path = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class RecommendationDB(Base):
    __tablename__ = "recommendations"

    id = Column(String, primary_key=True)
    event_id = Column(String, ForeignKey("events.event_id"), nullable=False)
    model_version_id = Column(String, ForeignKey("model_versions.id"), nullable=True)
    as_of = Column(DateTime(timezone=True), nullable=False)
    recommendation = Column(String, nullable=False)  # ACT or WAIT
    confidence = Column(String, nullable=False)      # High, Medium, Low
    p_now = Column(Float, nullable=False)
    expected_saving_fuel = Column(Float, nullable=False)
    risk_accepted = Column(Float, nullable=False, default=0.0)
    reason_codes = Column(JSON, nullable=False, default=list)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    event = relationship("EventDB", back_populates="recommendations")


class OperatorActionDB(Base):
    __tablename__ = "operator_actions"

    id = Column(String, primary_key=True)
    event_id = Column(String, ForeignKey("events.event_id"), nullable=False)
    recommendation_id = Column(String, ForeignKey("recommendations.id"), nullable=True)
    actor = Column(String, nullable=False, default="operator")
    action = Column(String, nullable=False)  # ACT, WAIT, OVERRIDE
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    event = relationship("EventDB", back_populates="actions")


class AuditLogDB(Base):
    """Append-only, SHA-256 hash-chained tamper-evident audit ledger."""
    __tablename__ = "audit_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    entity = Column(String, nullable=False)
    entity_id = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    prev_hash = Column(String, nullable=False)
    hash = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)


def canonical_time_str(val: Any) -> str:
    """Format any datetime or ISO string to canonical UTC string without ambiguity."""
    if isinstance(val, str):
        try:
            val = datetime.fromisoformat(val)
        except Exception:
            return val
    if isinstance(val, datetime):
        if val.tzinfo is None:
            val = val.replace(tzinfo=UTC)
        else:
            val = val.astimezone(UTC)
        return val.strftime("%Y-%m-%dT%H:%M:%S.%f") + "Z"
    return str(val)


def compute_audit_hash(prev_hash: str, payload: dict[str, Any], created_at: Any) -> str:
    """Canonical SHA-256 hash chaining formula: SHA-256(prev_hash || canonical_json(payload) || canonical_time)."""
    canonical_payload = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    time_str = canonical_time_str(created_at)
    content = f"{prev_hash}|{canonical_payload}|{time_str}"
    return hashlib.sha256(content.encode("utf-8")).hexdigest()
