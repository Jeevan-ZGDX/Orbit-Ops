"""Feature engineering pipeline for conjunction events with strict cut-off enforcement."""

from dataclasses import dataclass

import numpy as np

from mg_core.cdm import CDMRecord

FEATURE_NAMES = [
    "latest_risk",
    "latest_miss_distance",
    "latest_relative_speed",
    "latest_time_to_tca",
    "risk_trend",
    "miss_distance_trend",
    "risk_slope",
    "risk_std",
    "cdm_count_so_far",
    "latest_cov_trace",
    "covariance_shrinkage",
    "is_debris",
    "is_payload",
    "cutoff_time_to_tca",
    "avg_time_between_cdms",
]


@dataclass
class EventFeatureRow:
    event_id: str
    cutoff_days: float
    features: dict[str, float]
    final_risk: float
    is_dangerous: int  # 1 if final_risk >= threshold, else 0
    tca_time: str
    last_cdm_before_cutoff_id: str


def compute_current_state_features(cdms_before_cutoff: list[CDMRecord]) -> dict[str, float]:
    """Computes instantaneous state features at the cutoff CDM.
    
    Unit: risk (log10), miss_distance (m), relative_speed (m/s), time_to_tca (days).
    Cutoff dependency: Uses only the latest CDM where time_to_tca >= cutoff_days.
    """
    latest = cdms_before_cutoff[-1]
    return {
        "latest_risk": float(latest.risk),
        "latest_miss_distance": float(latest.miss_distance),
        "latest_relative_speed": float(latest.relative_speed),
        "latest_time_to_tca": float(latest.time_to_tca),
    }


def compute_trend_features(cdms_before_cutoff: list[CDMRecord]) -> dict[str, float]:
    """Computes risk and trajectory direction trends across pre-cutoff CDMs.
    
    Unit: risk change (delta log10), miss distance change (m), slope (delta log10 / day).
    Cutoff dependency: Uses chronological sequence of CDMs strictly before cutoff.
    """
    first = cdms_before_cutoff[0]
    latest = cdms_before_cutoff[-1]
    
    risk_trend = float(latest.risk - first.risk)
    miss_trend = float(latest.miss_distance - first.miss_distance)
    
    # Calculate risk slope with respect to elapsed time
    dt_days = (latest.creation_time - first.creation_time).total_seconds() / 86400.0
    if dt_days > 1e-4:
        risk_slope = risk_trend / dt_days
    else:
        risk_slope = 0.0

    return {
        "risk_trend": risk_trend,
        "miss_distance_trend": miss_trend,
        "risk_slope": risk_slope,
    }


def compute_stability_features(cdms_before_cutoff: list[CDMRecord]) -> dict[str, float]:
    """Computes risk volatility and message maturity.
    
    Unit: standard deviation (log10), count (integer).
    Cutoff dependency: Uses CDMs strictly before cutoff.
    """
    risks = [c.risk for c in cdms_before_cutoff]
    risk_std = float(np.std(risks)) if len(risks) > 1 else 0.0
    return {
        "risk_std": risk_std,
        "cdm_count_so_far": float(len(cdms_before_cutoff)),
    }


def compute_covariance_features(cdms_before_cutoff: list[CDMRecord]) -> dict[str, float]:
    """Computes positional uncertainty state and shrinkage.
    
    Unit: trace (metres), shrinkage (ratio 0-1).
    Cutoff dependency: Uses first and latest CDMs strictly before cutoff.
    """
    def cov_trace(c: CDMRecord) -> float:
        return float(c.c_sigma_r + c.c_sigma_t + c.c_sigma_n)

    first_trace = cov_trace(cdms_before_cutoff[0])
    latest_trace = cov_trace(cdms_before_cutoff[-1])
    
    denom = max(first_trace, 1.0)
    shrinkage = (first_trace - latest_trace) / denom
    
    return {
        "latest_cov_trace": latest_trace,
        "covariance_shrinkage": float(np.clip(shrinkage, -10.0, 1.0)),
    }


def compute_object_features(cdms_before_cutoff: list[CDMRecord]) -> dict[str, float]:
    """Encodes object classification context.
    
    Unit: binary indicator (0 or 1).
    Cutoff dependency: Read from cutoff CDM metadata.
    """
    latest = cdms_before_cutoff[-1]
    obj_type = (latest.c_object_type or "").upper()
    return {
        "is_debris": 1.0 if "DEBRIS" in obj_type else 0.0,
        "is_payload": 1.0 if "PAYLOAD" in obj_type else 0.0,
    }


def compute_timing_features(cdms_before_cutoff: list[CDMRecord]) -> dict[str, float]:
    """Computes observation cadence and remaining reaction time.
    
    Unit: cutoff_time_to_tca (days), avg_time_between_cdms (hours).
    Cutoff dependency: Timestamps of CDMs strictly before cutoff.
    """
    latest = cdms_before_cutoff[-1]
    if len(cdms_before_cutoff) >= 2:
        diffs = []
        for i in range(1, len(cdms_before_cutoff)):
            dt_sec = (cdms_before_cutoff[i].creation_time - cdms_before_cutoff[i-1].creation_time).total_seconds()
            diffs.append(dt_sec / 3600.0)
        avg_gap = float(np.mean(diffs)) if diffs else 8.0
    else:
        avg_gap = 8.0

    return {
        "cutoff_time_to_tca": float(latest.time_to_tca),
        "avg_time_between_cdms": max(avg_gap, 0.1),
    }


def extract_features_for_event(
    event_cdms: list[CDMRecord],
    cutoff_days: float = 2.0,
    danger_threshold: float = -6.0,
) -> EventFeatureRow | None:
    """Extract leak-free features for an event using only CDMs at or before the cutoff.
    
    Rule NFR-01: No feature may use data created after the cut-off time (time_to_tca < cutoff_days).
    """
    if not event_cdms:
        return None

    # Sort strictly by creation_time
    sorted_cdms = sorted(event_cdms, key=lambda c: c.creation_time)
    
    # Target: the final risk is taken from the last CDM of the event (lowest time_to_tca)
    final_cdm = min(sorted_cdms, key=lambda c: c.time_to_tca)
    final_risk = float(final_cdm.risk)
    is_dangerous = 1 if final_risk >= danger_threshold else 0

    # Cut-off rule: Filter strictly to CDMs with time_to_tca >= cutoff_days
    cdms_before_cutoff = [c for c in sorted_cdms if c.time_to_tca >= cutoff_days]

    if not cdms_before_cutoff:
        # No CDMs exist prior to cutoff window
        return None

    # Compute feature families
    feats: dict[str, float] = {}
    feats.update(compute_current_state_features(cdms_before_cutoff))
    feats.update(compute_trend_features(cdms_before_cutoff))
    feats.update(compute_stability_features(cdms_before_cutoff))
    feats.update(compute_covariance_features(cdms_before_cutoff))
    feats.update(compute_object_features(cdms_before_cutoff))
    feats.update(compute_timing_features(cdms_before_cutoff))

    latest_pre_cutoff = cdms_before_cutoff[-1]

    return EventFeatureRow(
        event_id=sorted_cdms[0].event_id,
        cutoff_days=cutoff_days,
        features=feats,
        final_risk=final_risk,
        is_dangerous=is_dangerous,
        tca_time=final_cdm.creation_time.isoformat(),
        last_cdm_before_cutoff_id=latest_pre_cutoff.cdm_id,
    )


def build_feature_dataset(
    all_cdms: list[CDMRecord],
    cutoff_days: float = 2.0,
    danger_threshold: float = -6.0,
) -> list[EventFeatureRow]:
    """Build feature dataset grouped across all events."""
    event_map: dict[str, list[CDMRecord]] = {}
    for c in all_cdms:
        event_map.setdefault(c.event_id, []).append(c)

    results: list[EventFeatureRow] = []
    for records in event_map.values():
        row = extract_features_for_event(records, cutoff_days=cutoff_days, danger_threshold=danger_threshold)
        if row is not None:
            results.append(row)

    # Sort deterministically by event_id
    results.sort(key=lambda r: r.event_id)
    return results
