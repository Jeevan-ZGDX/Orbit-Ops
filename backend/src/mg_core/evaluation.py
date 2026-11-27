"""Evaluation and backtesting suite comparing baseline and trained models."""

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
from sklearn.metrics import brier_score_loss, confusion_matrix, precision_score, recall_score

from mg_core.decision import DecisionInputs, evaluate_wait_or_act
from mg_core.features import EventFeatureRow
from mg_core.models import ManeuverGateModel, NaiveBaselineModel


@dataclass
class BacktestMetrics:
    total_events: int
    dangerous_events: int
    benign_events: int
    missed_dangerous: int  # False Negatives
    unnecessary_manoeuvres: int  # False Positives
    correct_actions: int  # True Positives
    correct_waits: int  # True Negatives
    precision: float
    recall: float
    brier_score: float
    estimated_fuel_spent: float
    fuel_saved_vs_baseline: float


def run_backtest_on_partition(
    model: ManeuverGateModel,
    baseline: NaiveBaselineModel,
    test_rows: list[EventFeatureRow],
    fuel_cost: float = 1.0,
    satellite_value: float = 1000.0,
) -> dict[str, Any]:
    """Run comprehensive backtest comparing ML model against Naive baseline on test partition."""
    if not test_rows:
        return {"error": "Empty test partition"}

    y_true = np.array([r.is_dangerous for r in test_rows])
    n_events = len(test_rows)
    n_dangerous = int(np.sum(y_true == 1))
    n_benign = int(np.sum(y_true == 0))

    # Baseline predictions
    baseline_probs = baseline.predict_proba(test_rows)
    baseline_preds = baseline.predict(test_rows)
    b_tn, b_fp, b_fn, b_tp = confusion_matrix(y_true, baseline_preds, labels=[0, 1]).ravel()
    baseline_fuel = float(np.sum(baseline_preds)) * fuel_cost
    baseline_brier = float(brier_score_loss(y_true, baseline_probs))

    # Model predictions with Decision Engine
    model_probs = model.predict_proba(test_rows)
    model_actions = []
    
    for i, r in enumerate(test_rows):
        p_now = float(model_probs[i])
        # Simple estimate of next risk and spike
        risk_trend = r.features.get("risk_trend", 0.0)
        p_next = float(np.clip(p_now + (0.05 if risk_trend > 0 else -0.05), 0.0, 1.0))
        p_spike = min(0.95, max(0.0, p_now * (0.015 if risk_trend > 0 else 0.01)))
        
        dec = evaluate_wait_or_act(
            DecisionInputs(
                p_dangerous_now=p_now,
                p_dangerous_next=p_next,
                p_spike_before_deadline=p_spike,
                fuel_cost=fuel_cost,
                satellite_value=satellite_value,
                hours_to_deadline=24.0,
                hours_to_next_cdm=6.0,
                hours_since_last_cdm=2.0,
                high_risk_threshold=0.50,
            )
        )
        model_actions.append(1 if dec.recommendation == "ACT" else 0)

    model_actions_arr = np.array(model_actions)
    m_tn, m_fp, m_fn, m_tp = confusion_matrix(y_true, model_actions_arr, labels=[0, 1]).ravel()
    model_fuel = float(np.sum(model_actions_arr)) * fuel_cost
    model_brier = float(brier_score_loss(y_true, model_probs))

    fuel_saved = max(0.0, baseline_fuel - model_fuel)

    # Generate trade-off curve by varying risk threshold
    thresholds = [round(t, 2) for t in np.linspace(0.1, 0.9, 9)]
    tradeoff_curve = []
    for th in thresholds:
        th_actions = (model_probs >= th).astype(int)
        _tn_t, fp_t, fn_t, _tp_t = confusion_matrix(y_true, th_actions, labels=[0, 1]).ravel()
        tradeoff_curve.append({
            "threshold": th,
            "missed_dangerous": int(fn_t),
            "unnecessary_manoeuvres": int(fp_t),
            "fuel_spent": float(np.sum(th_actions)) * fuel_cost,
        })

    # Bootstrap 95% confidence intervals on fuel savings and missed events
    n_bootstraps = 100
    rng = np.random.default_rng(42)
    boot_savings = []
    boot_missed = []
    for _ in range(n_bootstraps):
        idx = rng.choice(n_events, size=n_events, replace=True)
        b_act = baseline_preds[idx]
        m_act = model_actions_arr[idx]
        y_b = y_true[idx]
        boot_savings.append(float(np.sum(b_act) - np.sum(m_act)) * fuel_cost)
        boot_missed.append(int(np.sum((y_b == 1) & (m_act == 0))))

    saving_ci = (float(np.percentile(boot_savings, 2.5)), float(np.percentile(boot_savings, 97.5)))
    missed_ci = (int(np.percentile(boot_missed, 2.5)), int(np.percentile(boot_missed, 97.5)))

    baseline_metrics = BacktestMetrics(
        total_events=n_events,
        dangerous_events=n_dangerous,
        benign_events=n_benign,
        missed_dangerous=int(b_fn),
        unnecessary_manoeuvres=int(b_fp),
        correct_actions=int(b_tp),
        correct_waits=int(b_tn),
        precision=float(precision_score(y_true, baseline_preds, zero_division=0)),
        recall=float(recall_score(y_true, baseline_preds, zero_division=0)),
        brier_score=round(baseline_brier, 4),
        estimated_fuel_spent=round(baseline_fuel, 2),
        fuel_saved_vs_baseline=0.0,
    )

    model_metrics = BacktestMetrics(
        total_events=n_events,
        dangerous_events=n_dangerous,
        benign_events=n_benign,
        missed_dangerous=int(m_fn),
        unnecessary_manoeuvres=int(m_fp),
        correct_actions=int(m_tp),
        correct_waits=int(m_tn),
        precision=float(precision_score(y_true, model_actions_arr, zero_division=0)),
        recall=float(recall_score(y_true, model_actions_arr, zero_division=0)),
        brier_score=round(model_brier, 4),
        estimated_fuel_spent=round(model_fuel, 2),
        fuel_saved_vs_baseline=round(fuel_saved, 2),
    )

    return {
        "dataset_version": model.dataset_version,
        "model_version": f"{model.name}-{model.version}",
        "total_test_events": n_events,
        "dangerous_events_count": n_dangerous,
        "baseline": asdict(baseline_metrics),
        "model": asdict(model_metrics),
        "fuel_saving_ci_95": saving_ci,
        "missed_dangerous_ci_95": missed_ci,
        "tradeoff_curve": tradeoff_curve,
    }
