"""CDM (Conjunction Data Message) schema, parsing, and validation."""

import math
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class CDMRecord(BaseModel):
    """Validated representation of an individual Conjunction Data Message."""
    event_id: str = Field(..., min_length=1, description="Unique conjunction event identifier")
    cdm_id: str = Field(..., min_length=1, description="Unique message identifier")
    creation_time: datetime = Field(..., description="Message generation timestamp in UTC")
    time_to_tca: float = Field(..., ge=0.0, description="Time until closest approach in days")
    miss_distance: float = Field(..., ge=0.0, description="Estimated total miss distance at TCA in metres")
    relative_speed: float = Field(..., ge=0.0, description="Relative velocity at TCA in m/s")
    risk: float = Field(..., le=0.0, description="Estimated collision probability (log10 Pc)")
    max_risk_estimate: float = Field(..., description="Maximum possible collision risk (log10 Pc)")
    mission_id: str = Field(default="SAT-01", min_length=1, description="Target spacecraft identifier")
    c_object_type: str = Field(default="DEBRIS", min_length=1, description="Chaser object classification")
    c_sigma_r: float = Field(default=10.0, ge=0.0, description="Radial position 1-sigma uncertainty (m)")
    c_sigma_t: float = Field(default=50.0, ge=0.0, description="Along-track position 1-sigma uncertainty (m)")
    c_sigma_n: float = Field(default=20.0, ge=0.0, description="Cross-track position 1-sigma uncertainty (m)")

    @field_validator("creation_time", mode="before")
    @classmethod
    def ensure_utc(cls, v: Any) -> datetime:
        if isinstance(v, str):
            dt = datetime.fromisoformat(v)
        elif isinstance(v, datetime):
            dt = v
        else:
            raise ValueError(f"Cannot parse datetime from {v}")
        if dt.tzinfo is None:
            return dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC)

    @field_validator("risk", "max_risk_estimate", "miss_distance", "relative_speed", "time_to_tca", mode="after")
    @classmethod
    def check_finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError(f"Value must be finite, got {v}")
        return v


class ValidationRejection(BaseModel):
    record_ref: str
    reason: str
    raw_data: dict[str, Any] | None = None


class ValidationResult(BaseModel):
    valid_records: list[CDMRecord]
    rejections: list[ValidationRejection]
    rejection_counts: dict[str, int]
    events_kept: int
    events_rejected: int


def validate_cdm_dict(raw: dict[str, Any]) -> tuple[CDMRecord | None, str | None]:
    """Validate a single raw CDM dictionary against validation rules."""
    cdm_id = str(raw.get("cdm_id", raw.get("id", ""))).strip()
    if not cdm_id:
        return None, "MISSING_REQUIRED_FIELD: cdm_id"

    event_id = str(raw.get("event_id", "")).strip()
    if not event_id:
        return None, "MISSING_REQUIRED_FIELD: event_id"

    # Numeric checks for non-finite values
    numeric_fields = ["time_to_tca", "miss_distance", "relative_speed", "risk"]
    for field in numeric_fields:
        val = raw.get(field)
        if val is None or val == "":
            return None, f"MISSING_REQUIRED_FIELD: {field}"
        try:
            fval = float(val)
            if not math.isfinite(fval):
                return None, f"NON_FINITE_NUMERIC: {field} has value {fval}"
        except (ValueError, TypeError):
            return None, f"INVALID_NUMERIC: {field} cannot be cast to float"

    try:
        # Pre-validate bounds
        if float(raw["time_to_tca"]) < 0:
            return None, "TIME_AFTER_TCA: time_to_tca is negative"
        if float(raw["miss_distance"]) < 0:
            return None, "NEGATIVE_DISTANCE: miss_distance is negative"
        if float(raw["relative_speed"]) < 0:
            return None, "NEGATIVE_SPEED: relative_speed is negative"
        if float(raw["risk"]) > 0:
            return None, "INVALID_RISK: log10 risk must be <= 0"

        record = CDMRecord(
            event_id=event_id,
            cdm_id=cdm_id,
            creation_time=raw["creation_time"],
            time_to_tca=float(raw["time_to_tca"]),
            miss_distance=float(raw["miss_distance"]),
            relative_speed=float(raw["relative_speed"]),
            risk=float(raw["risk"]),
            max_risk_estimate=float(raw.get("max_risk_estimate", raw["risk"])),
            mission_id=str(raw.get("mission_id", "SAT-01")),
            c_object_type=str(raw.get("c_object_type", "DEBRIS")),
            c_sigma_r=float(raw.get("c_sigma_r", 10.0)),
            c_sigma_t=float(raw.get("c_sigma_t", 50.0)),
            c_sigma_n=float(raw.get("c_sigma_n", 20.0)),
        )
        return record, None
    except Exception as exc:
        return None, f"SCHEMA_VALIDATION_ERROR: {exc!s}"


def validate_and_group_cdms(raw_records: list[dict[str, Any]]) -> ValidationResult:
    """Validate a batch of raw records, deduplicate, group by event, and enforce event rules."""
    valid_records: list[CDMRecord] = []
    rejections: list[ValidationRejection] = []
    rejection_counts: dict[str, int] = {}

    seen_cdm_ids = set()

    for raw in raw_records:
        rec_ref = str(raw.get("cdm_id", raw.get("id", "UNKNOWN_RECORD")))
        
        # Rule 5: Detect duplicate CDM IDs and keep the first
        if rec_ref in seen_cdm_ids:
            reason = "DUPLICATE_CDM_ID"
            rejections.append(ValidationRejection(record_ref=rec_ref, reason=reason, raw_data=raw))
            rejection_counts[reason] = rejection_counts.get(reason, 0) + 1
            continue

        record, failure_reason = validate_cdm_dict(raw)
        if failure_reason:
            rejections.append(ValidationRejection(record_ref=rec_ref, reason=failure_reason, raw_data=raw))
            rejection_counts[failure_reason] = rejection_counts.get(failure_reason, 0) + 1
        else:
            seen_cdm_ids.add(rec_ref)
            valid_records.append(record)

    # Group valid records by event and sort by creation_time
    event_groups: dict[str, list[CDMRecord]] = {}
    for r in valid_records:
        event_groups.setdefault(r.event_id, []).append(r)

    final_valid_records: list[CDMRecord] = []
    events_kept = 0
    events_rejected = 0

    # Rule 4: Reject events that contain only one CDM, because trend features cannot be built
    for event_id, records in event_groups.items():
        if len(records) < 2:
            reason = "SINGLE_CDM_EVENT: Event has fewer than 2 CDMs, cannot build trend features"
            rejections.append(ValidationRejection(record_ref=event_id, reason=reason))
            rejection_counts[reason] = rejection_counts.get(reason, 0) + 1
            events_rejected += 1
            continue

        # Sort chronologically by creation_time
        records.sort(key=lambda x: x.creation_time)
        final_valid_records.extend(records)
        events_kept += 1

    return ValidationResult(
        valid_records=final_valid_records,
        rejections=rejections,
        rejection_counts=rejection_counts,
        events_kept=events_kept,
        events_rejected=events_rejected,
    )
