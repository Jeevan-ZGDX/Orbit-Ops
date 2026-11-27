"""Unit tests for CDM validation, parsing, and boundary-value rejections."""

from datetime import UTC

from mg_core.cdm import validate_and_group_cdms, validate_cdm_dict


def test_valid_cdm_record():
    raw = {
        "event_id": "EV-0001",
        "cdm_id": "CDM-0001-01",
        "creation_time": "2026-11-20T06:00:00Z",
        "time_to_tca": 3.5,
        "miss_distance": 1250.0,
        "relative_speed": 13500.0,
        "risk": -7.2,
        "max_risk_estimate": -5.1,
        "mission_id": "SAT-01",
        "c_object_type": "DEBRIS",
    }
    rec, err = validate_cdm_dict(raw)
    assert err is None
    assert rec is not None
    assert rec.event_id == "EV-0001"
    assert rec.creation_time.tzinfo == UTC


def test_reject_missing_required_fields():
    raw = {
        "event_id": "EV-0001",
        # missing cdm_id
        "creation_time": "2026-11-20T06:00:00Z",
        "time_to_tca": 3.5,
        "miss_distance": 1250.0,
        "relative_speed": 13500.0,
        "risk": -7.2,
    }
    rec, err = validate_cdm_dict(raw)
    assert rec is None
    assert "MISSING_REQUIRED_FIELD: cdm_id" in err


def test_reject_negative_distance():
    raw = {
        "event_id": "EV-0001",
        "cdm_id": "CDM-BAD-DIST",
        "creation_time": "2026-11-20T06:00:00Z",
        "time_to_tca": 3.5,
        "miss_distance": -10.0,
        "relative_speed": 13500.0,
        "risk": -7.2,
    }
    rec, err = validate_cdm_dict(raw)
    assert rec is None
    assert "NEGATIVE_DISTANCE" in err


def test_reject_time_after_tca():
    raw = {
        "event_id": "EV-0001",
        "cdm_id": "CDM-AFTER-TCA",
        "creation_time": "2026-11-20T06:00:00Z",
        "time_to_tca": -1.2,
        "miss_distance": 100.0,
        "relative_speed": 13500.0,
        "risk": -4.0,
    }
    rec, err = validate_cdm_dict(raw)
    assert rec is None
    assert "TIME_AFTER_TCA" in err


def test_reject_non_finite_numeric():
    raw = {
        "event_id": "EV-0001",
        "cdm_id": "CDM-NAN",
        "creation_time": "2026-11-20T06:00:00Z",
        "time_to_tca": float("nan"),
        "miss_distance": 100.0,
        "relative_speed": 13500.0,
        "risk": -4.0,
    }
    rec, err = validate_cdm_dict(raw)
    assert rec is None
    assert "NON_FINITE_NUMERIC" in err


def test_deduplicate_cdm_ids_and_reject_single_cdm_event():
    records = [
        # Event 1 with 2 CDMs
        {
            "event_id": "EV-0001",
            "cdm_id": "CDM-1",
            "creation_time": "2026-11-20T06:00:00Z",
            "time_to_tca": 4.0,
            "miss_distance": 1000.0,
            "relative_speed": 13000.0,
            "risk": -8.0,
        },
        # Duplicate of CDM-1
        {
            "event_id": "EV-0001",
            "cdm_id": "CDM-1",
            "creation_time": "2026-11-20T06:00:00Z",
            "time_to_tca": 4.0,
            "miss_distance": 1000.0,
            "relative_speed": 13000.0,
            "risk": -8.0,
        },
        {
            "event_id": "EV-0001",
            "cdm_id": "CDM-2",
            "creation_time": "2026-11-21T06:00:00Z",
            "time_to_tca": 3.0,
            "miss_distance": 900.0,
            "relative_speed": 13000.0,
            "risk": -7.5,
        },
        # Event 2 has only 1 CDM
        {
            "event_id": "EV-0002",
            "cdm_id": "CDM-SINGLE",
            "creation_time": "2026-11-21T06:00:00Z",
            "time_to_tca": 2.5,
            "miss_distance": 5000.0,
            "relative_speed": 12000.0,
            "risk": -9.0,
        },
    ]

    res = validate_and_group_cdms(records)
    assert res.events_kept == 1
    assert res.events_rejected == 1
    assert "DUPLICATE_CDM_ID" in res.rejection_counts
    assert any("SINGLE_CDM_EVENT" in r for r in res.rejection_counts)
