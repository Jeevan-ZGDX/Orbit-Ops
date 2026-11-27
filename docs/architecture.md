# ManeuverGate System Architecture

## 1. Overview & Separation of Concerns

ManeuverGate is architected into decoupled layers to ensure that business logic and decision-support algorithms remain testable without requiring databases, network sockets, or active web interfaces.

### Component Diagram

```
+--------------------------------------------------------------+
|                        Data Ingestion                        |
|  - Raw CDM dataset reader                                    |
|  - Pydantic schema validation & rejection logs               |
+------------------------------+-------------------------------+
                               |
                               v
+--------------------------------------------------------------+
|                       Feature Builder                        |
|  - Enforces 2.0-day decision cutoff strictly                 |
|  - State, trend, stability, covariance & cadence families    |
+------------------------------+-------------------------------+
                               |
                               v
+--------------------------------------------------------------+
|                     Model & Calibration                      |
|  - Baseline Naive Rule                                       |
|  - LightGBM Gradient-Boosted Trees (class-weighted)          |
|  - Isotonic / Platt probability calibration & Brier scoring  |
+------------------------------+-------------------------------+
                               |
                               v
+--------------------------------------------------------------+
|                    Wait-or-Act Decision                      |
|  - Pure function expected-cost evaluator                     |
|  - Safety overrides (high-risk, deadline, stale telemetry)   |
+------------------------------+-------------------------------+
                               |
                               v
+--------------------------------------------------------------+
|                   FastAPI Backend Service                    |
|  - REST endpoints, SSE stream, OpenAPI contract              |
|  - Cryptographic append-only SHA-256 audit ledger            |
+------------------------------+-------------------------------+
                               |
                               v
+--------------------------------------------------------------+
|                      Next.js Dashboard                       |
|  - Urgency event queue, replay timeline slider               |
|  - Decision cards, risk history charts, what-if simulator   |
+--------------------------------------------------------------+
```

## 2. Module Boundary Invariants

- `mg_core` contains all algorithms: CDM validation, feature extraction, model calibration, and the decision engine.
- `mg_core` has ZERO dependencies on `mg_api`, `mg_db`, or the frontend.
- `mg_db` handles database persistence (SQLite/PostgreSQL) and hash-chaining verification.
- `mg_api` exposes endpoints adhering to strict contract schemas.
- `frontend` interfaces strictly via HTTP JSON REST endpoints.
