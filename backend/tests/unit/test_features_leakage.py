"""Leakage test: verifying that modifying or adding post-cutoff CDMs has ZERO effect on extracted features."""

import copy
from datetime import UTC, datetime, timedelta

from mg_core.cdm import CDMRecord
from mg_core.features import extract_features_for_event


def make_sample_event_cdms():
    tca = datetime(2026, 11, 25, 12, 0, 0, tzinfo=UTC)
    
    # 2 CDMs before cutoff (time_to_tca >= 2.0 days)
    cdm1 = CDMRecord(
        event_id="EV-LEAK-TEST",
        cdm_id="CDM-01",
        creation_time=tca - timedelta(days=4.5),
        time_to_tca=4.5,
        miss_distance=3500.0,
        relative_speed=13000.0,
        risk=-8.5,
        max_risk_estimate=-6.5,
    )
    cdm2 = CDMRecord(
        event_id="EV-LEAK-TEST",
        cdm_id="CDM-02",
        creation_time=tca - timedelta(days=2.5),
        time_to_tca=2.5,
        miss_distance=2800.0,
        relative_speed=13000.0,
        risk=-7.8,
        max_risk_estimate=-5.5,
    )
    # 2 CDMs after cutoff (time_to_tca < 2.0 days)
    cdm3 = CDMRecord(
        event_id="EV-LEAK-TEST",
        cdm_id="CDM-03",
        creation_time=tca - timedelta(days=1.5),
        time_to_tca=1.5,
        miss_distance=800.0,
        relative_speed=13000.0,
        risk=-5.2,
        max_risk_estimate=-4.0,
    )
    cdm4 = CDMRecord(
        event_id="EV-LEAK-TEST",
        cdm_id="CDM-04",
        creation_time=tca - timedelta(days=0.5),
        time_to_tca=0.5,
        miss_distance=250.0,
        relative_speed=13000.0,
        risk=-3.1,
        max_risk_estimate=-2.5,
    )
    return [cdm1, cdm2, cdm3, cdm4]


def test_leakage_invariance_when_post_cutoff_altered():
    """Features extracted prior to 2.0-day cutoff must be 100% identical regardless of post-cutoff alterations."""
    original_cdms = make_sample_event_cdms()
    feat_baseline = extract_features_for_event(original_cdms, cutoff_days=2.0, danger_threshold=-6.0)
    assert feat_baseline is not None

    # Alter post-cutoff CDMs radically (change risk, miss distance, add synthetic future CDMs)
    altered_cdms = copy.deepcopy(original_cdms)
    altered_cdms[2].risk = -14.0
    altered_cdms[2].miss_distance = 50000.0
    altered_cdms[3].risk = -1.0
    altered_cdms[3].miss_distance = 10.0

    # Add extra post-cutoff CDM right before TCA
    extra_post_cutoff = CDMRecord(
        event_id="EV-LEAK-TEST",
        cdm_id="CDM-05-FUTURE",
        creation_time=datetime(2026, 11, 25, 11, 0, 0, tzinfo=UTC),
        time_to_tca=0.04,
        miss_distance=5.0,
        relative_speed=14000.0,
        risk=-0.5,
        max_risk_estimate=-0.1,
    )
    altered_cdms.append(extra_post_cutoff)

    feat_altered = extract_features_for_event(altered_cdms, cutoff_days=2.0, danger_threshold=-6.0)
    assert feat_altered is not None

    # Every single feature must match exactly
    for k, v in feat_baseline.features.items():
        assert v == feat_altered.features[k], f"Leakage detected on feature: {k}! {v} != {feat_altered.features[k]}"


def test_features_change_when_pre_cutoff_altered():
    """Features MUST change when pre-cutoff CDMs are modified."""
    original_cdms = make_sample_event_cdms()
    feat_baseline = extract_features_for_event(original_cdms, cutoff_days=2.0, danger_threshold=-6.0)

    altered_cdms = copy.deepcopy(original_cdms)
    altered_cdms[1].risk = -3.5  # Pre-cutoff CDM modified

    feat_altered = extract_features_for_event(altered_cdms, cutoff_days=2.0, danger_threshold=-6.0)
    assert feat_altered is not None
    assert feat_baseline.features["latest_risk"] != feat_altered.features["latest_risk"]
