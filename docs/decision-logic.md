# Wait-or-Act Decision Logic & Cost Model Specification

## 1. Mathematical Formulation

ManeuverGate computes the expected cost of two mutually exclusive actions available to a satellite flight dynamics team:

### Action A: ACT (Execute Immediate Manoeuvre)
$$\text{Cost}_{\text{ACT}} = C_{\text{fuel}} + (1 - p_{\text{now}}) \cdot C_{\text{unnecessary\_burn}}$$
- $C_{\text{fuel}}$: Direct propellant mass penalty.
- $(1 - p_{\text{now}})$: Probability that the conjunction would have passed harmlessly without thruster firing.
- $C_{\text{unnecessary\_burn}}$: Life-shortening penalty of wasted fuel (defaults to $C_{\text{fuel}}$).

### Action B: WAIT (Hold for Next Tracking Message)
$$\text{Cost}_{\text{WAIT}} = p_{\text{spike}} \cdot (C_{\text{fuel}} + C_{\text{missed\_event\_penalty}})$$
- $p_{\text{spike}}$: Probability that the collision risk escalates across the danger threshold before the decision deadline.
- $C_{\text{missed\_event\_penalty}}$: Asset replacement value if an avoidable collision occurs (defaults to $C_{\text{satellite}}$).

### Recommendation Rule
Recommend **WAIT** if:
1. $\text{Cost}_{\text{WAIT}} < \text{Cost}_{\text{ACT}}$, and
2. $T_{\text{deadline}} > T_{\text{next\_cdm}}$ (sufficient time remains before commitment point to receive another update).

Otherwise, recommend **ACT**.

---

## 2. Mandatory Safety Override Rules

1. **High Risk Threshold:** If calibrated collision risk $p_{\text{now}} \ge 0.50$, the system forces **ACT** regardless of cost optimization (`OVERRIDE_HIGH_RISK`).
2. **Deadline Imminence:** If remaining time until the maneuver execution deadline is less than the expected CDM cadence ($T_{\text{deadline}} < T_{\text{next\_cdm}}$), the system forces **ACT** (`DEADLINE_BEFORE_NEXT_CDM`).
3. **Data Stale Threshold:** If the latest CDM is older than 12 hours, the engine returns **DATA_UNAVAILABLE** with HTTP 503 (`STALE_DATA_THRESHOLD_EXCEEDED`).

---

## 3. Confidence Classification

- **High Confidence:** $|p_{\text{now}} - 0.50| \ge 0.20$ and data freshness is verified.
- **Medium Confidence:** $0.10 \le |p_{\text{now}} - 0.50| < 0.20$.
- **Low Confidence:** $|p_{\text{now}} - 0.50| < 0.10$ (borderline probability near the decision boundary).
