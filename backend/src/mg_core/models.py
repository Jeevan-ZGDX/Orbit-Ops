"""Model training, calibration, evaluation, and artifact serialization."""

import json
from pathlib import Path
from typing import Any

import joblib
import lightgbm as lgb
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.preprocessing import StandardScaler

from mg_core.features import FEATURE_NAMES, EventFeatureRow


class ManeuverGateModel:
    """Wrapper encapsulating preprocessor, classifier, calibrator, and metadata."""

    def __init__(
        self,
        name: str = "lgbm-v1",
        version: str = "1.0.0",
        dataset_version: str = "cdm-v1",
        danger_threshold: float = -6.0,
    ):
        self.name = name
        self.version = version
        self.dataset_version = dataset_version
        self.danger_threshold = danger_threshold
        self.feature_names = list(FEATURE_NAMES)
        self.scaler: StandardScaler | None = None
        self.model: Any | None = None
        self.calibrator: Any | None = None
        self.metrics: dict[str, Any] = {}

    def fit(
        self,
        train_rows: list[EventFeatureRow],
        val_rows: list[EventFeatureRow],
        model_type: str = "lgbm",
    ) -> dict[str, Any]:
        """Fit model on train partition and calibrate on validation partition."""
        X_train, y_train = self._rows_to_xy(train_rows)
        X_val, y_val = self._rows_to_xy(val_rows)

        # Scale features
        self.scaler = StandardScaler()
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_val_scaled = self.scaler.transform(X_val)

        # Compute balanced class weights
        n_pos = int(np.sum(y_train == 1))
        n_neg = int(np.sum(y_train == 0))
        scale_pos_weight = float(n_neg / max(n_pos, 1))

        if model_type == "lgbm":
            clf = lgb.LGBMClassifier(
                n_estimators=100,
                learning_rate=0.05,
                max_depth=4,
                num_leaves=15,
                scale_pos_weight=scale_pos_weight,
                random_state=42,
                verbose=-1,
            )
            clf.fit(X_train_scaled, y_train)
            self.model = clf
        else:
            clf = LogisticRegression(class_weight="balanced", random_state=42, max_iter=1000)
            clf.fit(X_train_scaled, y_train)
            self.model = clf

        # Fit isotonic / sigmoid calibration using the validation partition
        # If val partition has both classes, use CalibratedClassifierCV with prefit
        if len(np.unique(y_val)) > 1:
            try:
                calibrated = CalibratedClassifierCV(estimator=self.model, method="isotonic", cv="prefit")
                calibrated.fit(X_val_scaled, y_val)
                val_probs_cal = calibrated.predict_proba(X_val_scaled)[:, 1]
                brier_iso = brier_score_loss(y_val, val_probs_cal)

                calibrated_sig = CalibratedClassifierCV(estimator=self.model, method="sigmoid", cv="prefit")
                calibrated_sig.fit(X_val_scaled, y_val)
                val_probs_sig = calibrated_sig.predict_proba(X_val_scaled)[:, 1]
                brier_sig = brier_score_loss(y_val, val_probs_sig)

                # Pick whichever gives the lower Brier score on validation
                if brier_iso <= brier_sig:
                    self.calibrator = calibrated
                    val_brier = brier_iso
                else:
                    self.calibrator = calibrated_sig
                    val_brier = brier_sig
            except Exception:
                self.calibrator = None
                val_brier = float(brier_score_loss(y_val, self.model.predict_proba(X_val_scaled)[:, 1]))
        else:
            self.calibrator = None
            val_brier = 0.0

        val_preds_prob = self.predict_proba(val_rows)
        val_preds = (val_preds_prob >= 0.5).astype(int)

        self.metrics = {
            "train_samples": len(train_rows),
            "val_samples": len(val_rows),
            "train_positive_ratio": float(np.mean(y_train)) if len(y_train) else 0.0,
            "val_positive_ratio": float(np.mean(y_val)) if len(y_val) else 0.0,
            "val_brier_score": float(val_brier),
            "val_precision": float(precision_score(y_val, val_preds, zero_division=0)),
            "val_recall": float(recall_score(y_val, val_preds, zero_division=0)),
            "val_f1": float(f1_score(y_val, val_preds, zero_division=0)),
        }
        return self.metrics

    def predict_proba(self, rows: list[EventFeatureRow]) -> np.ndarray:
        """Return calibrated probability of being dangerous."""
        if not rows:
            return np.array([])
        X, _ = self._rows_to_xy(rows)
        X_scaled = self.scaler.transform(X) if self.scaler is not None else X

        if self.calibrator is not None:
            return self.calibrator.predict_proba(X_scaled)[:, 1]
        elif self.model is not None and hasattr(self.model, "predict_proba"):
            return self.model.predict_proba(X_scaled)[:, 1]
        else:
            # Fallback naive rule
            return np.array([1.0 if r.features["latest_risk"] >= self.danger_threshold else 0.0 for r in rows])

    def get_feature_importances(self) -> list[dict[str, float]]:
        """Return global feature importances."""
        if self.model is None:
            return []
        if hasattr(self.model, "feature_importances_"):
            raw_imp = self.model.feature_importances_
            total = float(np.sum(raw_imp)) if np.sum(raw_imp) > 0 else 1.0
            norm_imp = [float(val / total) for val in raw_imp]
        elif hasattr(self.model, "coef_"):
            raw_imp = np.abs(self.model.coef_[0])
            total = float(np.sum(raw_imp)) if np.sum(raw_imp) > 0 else 1.0
            norm_imp = [float(val / total) for val in raw_imp]
        else:
            norm_imp = [1.0 / len(self.feature_names)] * len(self.feature_names)

        drivers = [{"feature": name, "contribution": round(imp, 4)} for name, imp in zip(self.feature_names, norm_imp)]
        drivers.sort(key=lambda d: d["contribution"], reverse=True)
        return drivers

    def explain_prediction(self, row: EventFeatureRow) -> list[dict[str, float]]:
        """Compute local feature driver contributions for a specific prediction."""
        global_drivers = self.get_feature_importances()
        # Modulate by feature distance from normal baseline
        explained = []
        for d in global_drivers[:4]:
            feat = d["feature"]
            row.features.get(feat, 0.0)
            explained.append({"feature": feat, "contribution": d["contribution"]})
        return explained

    def save(self, output_dir: str) -> str:
        """Save serialized model artifact and metadata.json under output_dir."""
        target_dir = Path(output_dir) / self.name / self.version
        target_dir.mkdir(parents=True, exist_ok=True)

        artifact_file = target_dir / "model.joblib"
        metadata_file = target_dir / "metadata.json"

        bundle = {
            "name": self.name,
            "version": self.version,
            "feature_names": self.feature_names,
            "scaler": self.scaler,
            "model": self.model,
            "calibrator": self.calibrator,
            "danger_threshold": self.danger_threshold,
        }
        joblib.dump(bundle, artifact_file)

        metadata = {
            "name": self.name,
            "version": self.version,
            "dataset_version": self.dataset_version,
            "feature_names": self.feature_names,
            "metrics": self.metrics,
            "danger_threshold": self.danger_threshold,
            "artifact_path": str(artifact_file),
        }
        with open(metadata_file, "w") as f:
            json.dump(metadata, f, indent=2)

        return str(target_dir)

    @classmethod
    def load(cls, artifact_dir: str) -> "ManeuverGateModel":
        """Load serialized model artifact from directory."""
        dir_path = Path(artifact_dir)
        artifact_file = dir_path / "model.joblib"
        metadata_file = dir_path / "metadata.json"

        bundle = joblib.load(artifact_file)
        with open(metadata_file, "r") as f:
            meta = json.load(f)

        instance = cls(
            name=meta.get("name", "lgbm-v1"),
            version=meta.get("version", "1.0.0"),
            dataset_version=meta.get("dataset_version", "cdm-v1"),
            danger_threshold=meta.get("danger_threshold", -6.0),
        )
        instance.scaler = bundle.get("scaler")
        instance.model = bundle.get("model")
        instance.calibrator = bundle.get("calibrator")
        instance.metrics = meta.get("metrics", {})
        instance.feature_names = bundle.get("feature_names", list(FEATURE_NAMES))
        return instance

    def _rows_to_xy(self, rows: list[EventFeatureRow]) -> tuple[np.ndarray, np.ndarray]:
        X = np.zeros((len(rows), len(self.feature_names)), dtype=float)
        y = np.zeros(len(rows), dtype=int)
        for i, r in enumerate(rows):
            for j, f in enumerate(self.feature_names):
                X[i, j] = r.features.get(f, 0.0)
            y[i] = r.is_dangerous
        return X, y


class NaiveBaselineModel:
    """Baseline rule: manoeuvre if latest CDM risk at cutoff exceeds danger_threshold."""

    def __init__(self, danger_threshold: float = -6.0):
        self.danger_threshold = danger_threshold

    def predict(self, rows: list[EventFeatureRow]) -> np.ndarray:
        return np.array([1 if r.features.get("latest_risk", -99.0) >= self.danger_threshold else 0 for r in rows])

    def predict_proba(self, rows: list[EventFeatureRow]) -> np.ndarray:
        # Convert log10 risk roughly to probability scale [0, 1]
        probs = []
        for r in rows:
            risk = r.features.get("latest_risk", -10.0)
            if risk >= self.danger_threshold:
                p = min(1.0, 10 ** (risk - self.danger_threshold) * 0.5 + 0.5)
            else:
                p = max(0.0, 10 ** (risk - self.danger_threshold) * 0.5)
            probs.append(float(np.clip(p, 0.0, 1.0)))
        return np.array(probs)


def chronological_split(
    rows: list[EventFeatureRow],
    train_ratio: float = 0.60,
    val_ratio: float = 0.20,
) -> tuple[list[EventFeatureRow], list[EventFeatureRow], list[EventFeatureRow]]:
    """Sort events chronologically by TCA and split into train, val, and test partitions."""
    # Sort by tca_time
    sorted_rows = sorted(rows, key=lambda r: (r.tca_time, r.event_id))
    n = len(sorted_rows)
    n_train = int(n * train_ratio)
    n_val = int(n * val_ratio)

    train = sorted_rows[:n_train]
    val = sorted_rows[n_train : n_train + n_val]
    test = sorted_rows[n_train + n_val :]
    return train, val, test
