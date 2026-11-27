# ManeuverGate Evaluation & Backtest Report

**Date**: 2026-11-27 16:54:38 UTC  
**Dataset Version**: `esa-kelvins-v1`  
**Model Version**: `lgbm-v1-1.0.0`  
**Decision Cut-off**: 2.0 days before TCA  

---

## 1. Executive Summary

| Metric | Naive Baseline | ManeuverGate Model | Difference / Benefit |
|---|---|---|---|
| **Total Test Events** | 365 | 365 | - |
| **Dangerous Events** | 61 | 61 | - |
| **Missed Dangerous (FN)** | 3 | 2 | **1** collisions prevented |
| **Unnecessary Burns (FP)** | 5 | 15 | **-10** net burns avoided |
| **Precision** | 0.921 | 0.797 | +-0.123 |
| **Recall** | 0.951 | 0.967 | +0.016 |
| **Brier Score (Calibration)** | 0.0250 | 0.0256 | Lower is better |
| **Estimated Fuel Saved** | 0.0 units | **0.0 units** | **95% CI: [-16.0, -5.0]** |

---

## 2. Trade-Off Curve (Missed Events vs Unnecessary Manoeuvres)

```json
[
  {
    "threshold": 0.1,
    "missed_dangerous": 2,
    "unnecessary_manoeuvres": 21,
    "fuel_spent": 80.0
  },
  {
    "threshold": 0.2,
    "missed_dangerous": 2,
    "unnecessary_manoeuvres": 15,
    "fuel_spent": 74.0
  },
  {
    "threshold": 0.3,
    "missed_dangerous": 2,
    "unnecessary_manoeuvres": 12,
    "fuel_spent": 71.0
  },
  {
    "threshold": 0.4,
    "missed_dangerous": 2,
    "unnecessary_manoeuvres": 11,
    "fuel_spent": 70.0
  },
  {
    "threshold": 0.5,
    "missed_dangerous": 2,
    "unnecessary_manoeuvres": 10,
    "fuel_spent": 69.0
  },
  {
    "threshold": 0.6,
    "missed_dangerous": 3,
    "unnecessary_manoeuvres": 7,
    "fuel_spent": 65.0
  },
  {
    "threshold": 0.7,
    "missed_dangerous": 4,
    "unnecessary_manoeuvres": 7,
    "fuel_spent": 64.0
  },
  {
    "threshold": 0.8,
    "missed_dangerous": 5,
    "unnecessary_manoeuvres": 5,
    "fuel_spent": 61.0
  },
  {
    "threshold": 0.9,
    "missed_dangerous": 13,
    "unnecessary_manoeuvres": 3,
    "fuel_spent": 51.0
  }
]
```

---

## 3. Mandatory Safety & Limitations Notice

1. **Decision Support Only**: ManeuverGate provides probabilistic decision support. A certified human flight dynamics operator must review and confirm all orbital manoeuvres.
2. **Next-CDM Approximation**: In this release, the next-CDM forecast uses trend extrapolation over recent message histories.
3. **Historical Performance**: Past performance on historical ESA Kelvins data does not guarantee zero false negatives under unmodelled orbital space perturbations.
