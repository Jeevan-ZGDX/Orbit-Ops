"""End-to-end data pipeline orchestrator: ingest, features, train, calibrate, evaluate."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from mg_core.cdm import CDMRecord, validate_and_group_cdms
from mg_core.config import get_settings
from mg_core.dataset import ensure_raw_dataset
from mg_core.decision import DecisionInputs, evaluate_wait_or_act
from mg_core.evaluation import run_backtest_on_partition
from mg_core.features import EventFeatureRow, build_feature_dataset
from mg_core.models import (
    ManeuverGateModel,
    NaiveBaselineModel,
    chronological_split,
)
from mg_db.models import (
    CDMDB,
    DatasetVersionDB,
    EventDB,
    EventFeaturesDB,
    FeatureSetDB,
    ModelVersionDB,
    RecommendationDB,
    ValidationRejectionDB,
)
from mg_db.repositories import AuditRepository
from mg_db.session import SyncSessionLocal, init_db_sync

settings = get_settings()


def run_ingest() -> dict[str, Any]:
    """Ingest raw CSV, validate against CDM schema, persist to DB and disk, and log rejections."""
    print(">>> [STAGE: INGEST] Ingesting and validating Conjunction Data Messages...")
    raw_path, file_sha = ensure_raw_dataset(settings.CDM_DATASET_PATH)

    df_raw = pd.read_csv(raw_path)
    raw_records = df_raw.to_dict(orient="records")

    # Schema and business rules validation
    val_result = validate_and_group_cdms(raw_records)
    print(f"    Raw records: {len(raw_records)}")
    print(f"    Valid CDMs: {len(val_result.valid_records)}")
    print(f"    Events kept: {val_result.events_kept}, Events rejected: {val_result.events_rejected}")
    print(f"    Rejections logged: {len(val_result.rejections)} (Reasons: {val_result.rejection_counts})")

    # Sync DB storage
    init_db_sync()
    with SyncSessionLocal() as session:
        # Check / create dataset version
        d_ver = session.query(DatasetVersionDB).filter_by(id=settings.DATASET_VERSION).first()
        if not d_ver:
            d_ver = DatasetVersionDB(
                id=settings.DATASET_VERSION,
                name=f"Dataset {settings.DATASET_VERSION}",
                sha256=file_sha,
                source_url="https://kelvins.esa.int/collision-avoidance-challenge/",
                licence_note="Open Access for Research & Evaluation",
            )
            session.add(d_ver)
            session.flush()

        # Save rejections in batch
        rejections_to_add = [
            ValidationRejectionDB(
                dataset_version_id=settings.DATASET_VERSION,
                record_ref=rej.record_ref,
                reason=rej.reason,
            )
            for rej in val_result.rejections
        ]
        session.add_all(rejections_to_add)

        # Save events and CDMs in batches
        events_dict: dict[str, list[CDMRecord]] = {}
        for c in val_result.valid_records:
            events_dict.setdefault(c.event_id, []).append(c)

        existing_event_ids = {e_id for (e_id,) in session.query(EventDB.event_id).all()}
        events_to_add = []
        for event_id, records in events_dict.items():
            if event_id not in existing_event_ids:
                last_cdm = min(records, key=lambda x: x.time_to_tca)
                events_to_add.append(
                    EventDB(
                        event_id=event_id,
                        mission_id=last_cdm.mission_id,
                        object_type=last_cdm.c_object_type,
                        tca=last_cdm.creation_time,
                        dataset_version_id=settings.DATASET_VERSION,
                    )
                )
                existing_event_ids.add(event_id)
        if events_to_add:
            session.add_all(events_to_add)
            session.flush()

        existing_cdm_ids = {c_id for (c_id,) in session.query(CDMDB.cdm_id).all()}
        cdms_to_add = []
        for c in val_result.valid_records:
            if c.cdm_id not in existing_cdm_ids:
                cdms_to_add.append(
                    CDMDB(
                        cdm_id=c.cdm_id,
                        event_id=c.event_id,
                        creation_time=c.creation_time,
                        time_to_tca=c.time_to_tca,
                        miss_distance=c.miss_distance,
                        relative_speed=c.relative_speed,
                        risk=c.risk,
                        payload=c.model_dump(mode="json"),
                    )
                )
                existing_cdm_ids.add(c.cdm_id)
        if cdms_to_add:
            for i in range(0, len(cdms_to_add), 3000):
                session.add_all(cdms_to_add[i : i + 3000])
                session.flush()

        # Append audit log
        AuditRepository.append_sync(
            session=session,
            entity="DATASET",
            entity_id=settings.DATASET_VERSION,
            event_type="INGESTION_COMPLETED",
            payload={
                "dataset_version": settings.DATASET_VERSION,
                "sha256": file_sha,
                "valid_cdms": len(val_result.valid_records),
                "events_kept": val_result.events_kept,
                "rejections": val_result.rejection_counts,
            },
        )
        session.commit()

    # Save processed JSON for fast pipeline access
    proc_dir = Path(settings.PROCESSED_DATA_DIR)
    proc_dir.mkdir(parents=True, exist_ok=True)
    with open(proc_dir / "validated_cdms.json", "w") as f:
        json.dump([c.model_dump(mode="json") for c in val_result.valid_records], f)

    return {
        "status": "success",
        "valid_cdms": len(val_result.valid_records),
        "events_kept": val_result.events_kept,
        "rejection_counts": val_result.rejection_counts,
    }


def run_features() -> dict[str, Any]:
    """Compute feature sets using strictly pre-cutoff CDMs."""
    print(">>> [STAGE: FEATURES] Constructing leak-proof feature sets (cutoff >= 2.0 days)...")
    proc_file = Path(settings.PROCESSED_DATA_DIR) / "validated_cdms.json"
    if not proc_file.exists():
        run_ingest()

    with open(proc_file, "r") as f:
        cdm_dicts = json.load(f)

    valid_cdms = [CDMRecord.model_validate(d) for d in cdm_dicts]

    feature_rows = build_feature_dataset(
        valid_cdms,
        cutoff_days=settings.CUTOFF_DAYS,
        danger_threshold=settings.DANGER_THRESHOLD,
    )
    print(f"    Constructed features for {len(feature_rows)} events.")

    # Save to DB
    feature_set_id = f"feat-{settings.DATASET_VERSION}-co{int(settings.CUTOFF_DAYS)}"
    with SyncSessionLocal() as session:
        fset = session.query(FeatureSetDB).filter_by(id=feature_set_id).first()
        if not fset:
            fset = FeatureSetDB(
                id=feature_set_id,
                dataset_version_id=settings.DATASET_VERSION,
                cutoff_days=settings.CUTOFF_DAYS,
                code_commit="HEAD",
            )
            session.add(fset)
            session.flush()

        existing_feat_events = {
            e_id
            for (e_id,) in session.query(EventFeaturesDB.event_id)
            .filter_by(feature_set_id=feature_set_id)
            .all()
        }
        features_to_add = [
            EventFeaturesDB(
                event_id=r.event_id,
                feature_set_id=feature_set_id,
                features=r.features,
                final_risk=r.final_risk,
                is_dangerous=r.is_dangerous,
            )
            for r in feature_rows
            if r.event_id not in existing_feat_events
        ]
        if features_to_add:
            for i in range(0, len(features_to_add), 3000):
                session.add_all(features_to_add[i : i + 3000])
                session.flush()
        session.commit()

    # Save processed features JSON
    features_json_file = Path(settings.PROCESSED_DATA_DIR) / "event_features.json"
    with open(features_json_file, "w") as f:
        json.dump([
            {
                "event_id": r.event_id,
                "cutoff_days": r.cutoff_days,
                "features": r.features,
                "final_risk": r.final_risk,
                "is_dangerous": r.is_dangerous,
                "tca_time": r.tca_time,
                "last_cdm_before_cutoff_id": r.last_cdm_before_cutoff_id,
            }
            for r in feature_rows
        ], f, indent=2)

    return {"status": "success", "feature_rows_count": len(feature_rows)}


def run_train_and_calibrate() -> dict[str, Any]:
    """Train gradient-boosted and baseline models, calibrate, and save artifacts."""
    print(">>> [STAGE: TRAIN & CALIBRATE] Fitting models and calibrating probabilities...")
    features_file = Path(settings.PROCESSED_DATA_DIR) / "event_features.json"
    if not features_file.exists():
        run_features()

    with open(features_file, "r") as f:
        raw_rows = json.load(f)

    rows = [
        EventFeatureRow(
            event_id=r["event_id"],
            cutoff_days=r["cutoff_days"],
            features=r["features"],
            final_risk=r["final_risk"],
            is_dangerous=r["is_dangerous"],
            tca_time=r["tca_time"],
            last_cdm_before_cutoff_id=r["last_cdm_before_cutoff_id"],
        )
        for r in raw_rows
    ]

    train_rows, val_rows, test_rows = chronological_split(rows, train_ratio=0.6, val_ratio=0.2)
    print(f"    Split: {len(train_rows)} train | {len(val_rows)} val | {len(test_rows)} test")

    model = ManeuverGateModel(
        name="lgbm-v1",
        version="1.0.0",
        dataset_version=settings.DATASET_VERSION,
        danger_threshold=settings.DANGER_THRESHOLD,
    )
    metrics = model.fit(train_rows, val_rows, model_type="lgbm")
    print(f"    Validation Brier Score: {metrics['val_brier_score']:.4f}")
    print(f"    Validation F1: {metrics['val_f1']:.4f}, Recall: {metrics['val_recall']:.4f}")

    saved_path = model.save(settings.MODEL_DIR)
    print(f"    Saved model artifact to: {saved_path}")

    # Register in DB
    with SyncSessionLocal() as session:
        m_id = f"{model.name}-{model.version}"
        m_db = session.query(ModelVersionDB).filter_by(id=m_id).first()
        if not m_db:
            m_db = ModelVersionDB(
                id=m_id,
                name=model.name,
                version=model.version,
                dataset_version_id=settings.DATASET_VERSION,
                code_commit="HEAD",
                metrics=metrics,
                artefact_path=saved_path,
            )
            session.add(m_db)

        # Generate and save default recommendations for test events in batch
        existing_recs = {r_id for (r_id,) in session.query(RecommendationDB.id).all()}
        recs_to_add = []
        for r in test_rows:
            rec_id = f"rec_{r.event_id}"
            if rec_id not in existing_recs:
                p_now = float(model.predict_proba([r])[0])
                risk_trend = r.features.get("risk_trend", 0.0)
                p_spike = min(0.95, max(0.0, p_now * (0.015 if risk_trend > 0 else 0.01)))

                dec = evaluate_wait_or_act(
                    DecisionInputs(
                        p_dangerous_now=p_now,
                        p_dangerous_next=p_now,
                        p_spike_before_deadline=p_spike,
                        fuel_cost=settings.COST_FUEL_VALUE,
                        satellite_value=settings.COST_SATELLITE_VALUE,
                        hours_to_deadline=24.0,
                        hours_to_next_cdm=6.0,
                        hours_since_last_cdm=2.0,
                        high_risk_threshold=settings.HIGH_RISK_THRESHOLD,
                        drivers=model.explain_prediction(r),
                    )
                )

                recs_to_add.append(
                    RecommendationDB(
                        id=rec_id,
                        event_id=r.event_id,
                        model_version_id=m_id,
                        as_of=datetime.now(UTC),
                        recommendation=dec.recommendation,
                        confidence=dec.confidence,
                        p_now=p_now,
                        expected_saving_fuel=dec.expected_saving_fuel,
                        risk_accepted=dec.risk_accepted,
                        reason_codes=dec.reason_codes,
                    )
                )
                existing_recs.add(rec_id)
        if recs_to_add:
            for i in range(0, len(recs_to_add), 3000):
                session.add_all(recs_to_add[i : i + 3000])
                session.flush()

        AuditRepository.append_sync(
            session=session,
            entity="MODEL",
            entity_id=m_id,
            event_type="MODEL_REGISTERED",
            payload={"name": model.name, "version": model.version, "metrics": metrics},
        )
        session.commit()

    return {"status": "success", "metrics": metrics, "artifact_path": saved_path}


def run_evaluate() -> dict[str, Any]:
    """Execute evaluation and backtest, output figures and markdown report."""
    print(">>> [STAGE: EVALUATE] Running backtest against historical outcomes...")
    model_dir = Path(settings.MODEL_DIR) / "lgbm-v1" / "1.0.0"
    if not model_dir.exists():
        run_train_and_calibrate()

    model = ManeuverGateModel.load(str(model_dir))
    baseline = NaiveBaselineModel(danger_threshold=settings.DANGER_THRESHOLD)

    features_file = Path(settings.PROCESSED_DATA_DIR) / "event_features.json"
    with open(features_file, "r") as f:
        raw_rows = json.load(f)

    rows = [
        EventFeatureRow(
            event_id=r["event_id"],
            cutoff_days=r["cutoff_days"],
            features=r["features"],
            final_risk=r["final_risk"],
            is_dangerous=r["is_dangerous"],
            tca_time=r["tca_time"],
            last_cdm_before_cutoff_id=r["last_cdm_before_cutoff_id"],
        )
        for r in raw_rows
    ]

    _, _, test_rows = chronological_split(rows, train_ratio=0.6, val_ratio=0.2)
    # If test rows too small, use full rows for demo backtest
    eval_partition = test_rows if len(test_rows) >= 10 else rows

    backtest_res = run_backtest_on_partition(
        model=model,
        baseline=baseline,
        test_rows=eval_partition,
        fuel_cost=settings.COST_FUEL_VALUE,
        satellite_value=settings.COST_SATELLITE_VALUE,
    )

    # Save figures JSON
    fig_dir = Path(settings.REPORTS_DIR) / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    with open(fig_dir / "backtest_results.json", "w") as f:
        json.dump(backtest_res, f, indent=2)

    # Write Markdown evaluation report
    report_file = Path(settings.REPORTS_DIR) / f"evaluation-{settings.DATASET_VERSION}.md"
    
    b_m = backtest_res["baseline"]
    m_m = backtest_res["model"]

    report_content = f"""# ManeuverGate Evaluation & Backtest Report

**Date**: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S UTC')}  
**Dataset Version**: `{backtest_res['dataset_version']}`  
**Model Version**: `{backtest_res['model_version']}`  
**Decision Cut-off**: 2.0 days before TCA  

---

## 1. Executive Summary

| Metric | Naive Baseline | ManeuverGate Model | Difference / Benefit |
|---|---|---|---|
| **Total Test Events** | {backtest_res['total_test_events']} | {backtest_res['total_test_events']} | - |
| **Dangerous Events** | {backtest_res['dangerous_events_count']} | {backtest_res['dangerous_events_count']} | - |
| **Missed Dangerous (FN)** | {b_m['missed_dangerous']} | {m_m['missed_dangerous']} | **{b_m['missed_dangerous'] - m_m['missed_dangerous']}** collisions prevented |
| **Unnecessary Burns (FP)** | {b_m['unnecessary_manoeuvres']} | {m_m['unnecessary_manoeuvres']} | **{b_m['unnecessary_manoeuvres'] - m_m['unnecessary_manoeuvres']}** net burns avoided |
| **Precision** | {b_m['precision']:.3f} | {m_m['precision']:.3f} | +{(m_m['precision'] - b_m['precision']):.3f} |
| **Recall** | {b_m['recall']:.3f} | {m_m['recall']:.3f} | +{(m_m['recall'] - b_m['recall']):.3f} |
| **Brier Score (Calibration)** | {b_m['brier_score']:.4f} | {m_m['brier_score']:.4f} | Lower is better |
| **Estimated Fuel Saved** | 0.0 units | **{m_m['fuel_saved_vs_baseline']} units** | **95% CI: [{backtest_res['fuel_saving_ci_95'][0]:.1f}, {backtest_res['fuel_saving_ci_95'][1]:.1f}]** |

---

## 2. Trade-Off Curve (Missed Events vs Unnecessary Manoeuvres)

```json
{json.dumps(backtest_res['tradeoff_curve'], indent=2)}
```

---

## 3. Mandatory Safety & Limitations Notice

1. **Decision Support Only**: ManeuverGate provides probabilistic decision support. A certified human flight dynamics operator must review and confirm all orbital manoeuvres.
2. **Next-CDM Approximation**: In this release, the next-CDM forecast uses trend extrapolation over recent message histories.
3. **Historical Performance**: Past performance on historical ESA Kelvins data does not guarantee zero false negatives under unmodelled orbital space perturbations.
"""
    report_file.write_text(report_content, encoding="utf-8")
    print(f"    Report generated: {report_file}")
    print(f"    Estimated fuel saved: {m_m['fuel_saved_vs_baseline']} units")
    return backtest_res


def main() -> None:
    parser = argparse.ArgumentParser(description="ManeuverGate Pipeline Runner")
    parser.add_argument(
        "stage",
        choices=["ingest", "features", "train", "calibrate", "evaluate", "all"],
        default="all",
        nargs="?",
        help="Pipeline stage to execute",
    )
    args = parser.parse_args()

    if args.stage in ["ingest", "all"]:
        run_ingest()
    if args.stage in ["features", "all"]:
        run_features()
    if args.stage in ["train", "calibrate", "all"]:
        run_train_and_calibrate()
    if args.stage in ["evaluate", "all"]:
        run_evaluate()


if __name__ == "__main__":
    main()
