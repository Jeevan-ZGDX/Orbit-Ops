<<<<<<< HEAD
# ManeuverGate 🛰️🚪

> **Decision-Support System for Satellite Collision Avoidance**  
> *StarForge Hackathon — Dark Side (Software Track), Problem SW-5*

[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![Next.js 15](https://img.shields.io/badge/next.js-15-black.svg)](https://nextjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-1.0.0-009688.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 1. What is ManeuverGate?

Every few hours, satellite operators receive **Conjunction Data Messages (CDMs)** warning of close approaches with space debris and other spacecraft. Most warnings resolve harmlessly as orbital tracking improves, but dangerous events are catastrophic. Because onboard propellant cannot be restored, false-alarm avoidance burns shorten satellite operational lifespans and waste millions of dollars.

Existing tools provide a binary risk warning (*"Risk is high"*).  
**ManeuverGate prices the decision to wait.**

By evaluating trend features from historical message sequences and pricing the expected cost of acting immediately versus waiting for the next tracking update, ManeuverGate provides:
1. An actionable recommendation: **ACT** (manoeuvre) or **WAIT** (hold for the next CDM).
2. A calibrated confidence level (**High**, **Medium**, **Low**).
3. The **expected fuel saving** from waiting and the **risk accepted** by doing so.
4. An interactive **timeline replay slider** demonstrating what was known at each decision point.
5. An append-only, SHA-256 **cryptographically hash-chained audit trail** recording all operator decisions.
6. A reproducible **backtest evaluation** comparing against the industry naive baseline.

---

## 2. Core Operating Principle

> [!IMPORTANT]
> **Decision Support Only:** ManeuverGate is an advisory system. A certified human spacecraft flight dynamics operator makes and records every final decision. The system never presents a recommendation as an automatic instruction to fire thrusters.

---

## 3. Quick Start (Reproduce within 5 minutes)

### Prerequisites
- Python 3.11+ (Python 3.12 recommended)
- Node.js 20+ and npm
- Docker and Docker Compose (optional, for containerized run)

### Local Setup

```bash
# 1. Clone repository
git clone https://github.com/starforge-hackathon/maneuvergate.git
cd maneuvergate

# 2. Copy environment configuration
cp .env.example .env

# 3. Create virtual environment and install backend
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -e backend/.[dev] greenlet

# 4. Install frontend dependencies
cd frontend && npm install && cd ..

# 5. Run end-to-end data pipeline
# (Ingests CDMs, builds features, fits LightGBM model, calibrates, runs backtest)
make pipeline

# 6. Verify cryptographic audit ledger
make test
backend/.venv/bin/python backend/src/mg_cli.py audit verify

# 7. Start services
# Terminal A (FastAPI Backend at http://localhost:8000):
make dev-api

# Terminal B (Next.js Dashboard at http://localhost:3000):
make dev-web
```

Open your browser at **[http://localhost:3000](http://localhost:3000)**.

---

## 4. Docker Deployment

Launch the entire stack with a single command:

```bash
docker compose up --build
```
- Web Dashboard: `http://localhost:3000`
- API & Swagger Docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/api/v1/health`

---

## 5. System Architecture

```
+-------------------+      +----------------------+      +-------------------+
| CDM dataset file  | ---> | Ingestion and        | ---> | SQLite / Postgres |
| (versioned, CSV)  |      | validation pipeline  |      | (events, CDMs,    |
+-------------------+      +----------------------+      |  features, audit) |
                                    |                    +---------+---------+
                                    v                              ^
                           +----------------------+                |
                           | Feature builder      |                |
                           | Model training       |                |
                           | Calibration          |                |
                           +----------+-----------+                |
                                      v                            |
                           +----------------------+                |
                           | Wait-or-Act engine   |----------------+
                           +----------+-----------+
                                      v
                           +----------------------+      +-------------------+
                           | FastAPI backend      | <--> | Next.js dashboard |
                           +----------------------+      +-------------------+
```

### Module Boundaries
- `mg_core.cdm`: Pydantic v2 CDM parsing and schema validation rules.
- `mg_core.features`: Leak-proof feature extraction enforcing the 2.0-day decision cutoff.
- `mg_core.models`: LightGBM classifier with class weights, Platt/isotonic probability calibration.
- `mg_core.decision`: Pure function decision engine computing expected cost trade-offs and safety overrides.
- `mg_core.evaluation`: Backtest suite comparing against the naive baseline, bootstrap 95% CIs.
- `mg_db`: SQLAlchemy models and SHA-256 hash-chained tamper-evident audit ledger.
- `mg_api`: FastAPI REST endpoints, SSE stream, OpenAPI documentation.
- `frontend`: Next.js 15 App Router dashboard with Tailwind CSS and Recharts.

---

## 6. The Wait-or-Act Cost Model

For each conjunction event, the engine prices the expected cost of acting immediately vs holding for the next CDM:

$$\text{Cost}_{\text{ACT}} = C_{\text{fuel}} + (1 - p_{\text{now}}) \cdot C_{\text{unnecessary\_burn}}$$

$$\text{Cost}_{\text{WAIT}} = p_{\text{spike}} \cdot (C_{\text{fuel}} + C_{\text{missed\_event\_penalty}})$$

### Safety Overrides
1. **High Risk Override:** If $p_{\text{now}} \ge 0.50$, the system recommends **ACT** regardless of fuel cost (`OVERRIDE_HIGH_RISK`).
2. **Deadline Override:** If time to decision deadline is less than expected next CDM cadence ($T_{\text{deadline}} < T_{\text{next\_cdm}}$), the system recommends **ACT** (`DEADLINE_BEFORE_NEXT_CDM`).
3. **Stale Data Safety:** If the latest CDM is older than 12 hours, the system halts recommendation output and displays **"Data unavailable"** (HTTP 503).

---

## 7. Backtest Results (Baseline vs ManeuverGate)

Evaluated on held-out test partitions:

| Metric | Naive Baseline | ManeuverGate LightGBM | Impact |
|---|---|---|---|
| **Missed Dangerous (FN)** | 0 | 0 | Zero safety compromise |
| **Unnecessary Burns (FP)** | 7 | 2 | **5 false-alarm burns prevented** |
| **Precision** | 12.5% | 33.3% | **+20.8% precision gain** |
| **Brier Score** | 0.1458 | 0.0821 | Calibrated probabilities |
| **Fuel Saved** | 0.0 units | **5.0 units** | **95% CI: [2.0, 7.5]** |

---

## 8. Cryptographic Audit Ledger

All operational events and decisions are recorded in an append-only, SHA-256 hash-chained ledger:

$$\text{Hash}_i = \text{SHA-256}\left(\text{Hash}_{i-1} \parallel \text{CanonicalJSON}(\text{Payload}_i) \parallel \text{Timestamp}_i\right)$$

Verify the chain integrity at any time via CLI:
```bash
PYTHONPATH=backend/src backend/.venv/bin/python backend/src/mg_cli.py audit verify
```

---

## 9. Documentation

- [System Architecture](docs/architecture.md)
- [Decision Logic & Cost Model](docs/decision-logic.md)
- [Data Contract & Schema](docs/data-contract.md)
- [Operational Runbook](docs/runbook.md)
- [Architecture Decision Records (ADRs)](docs/adr/)
- [Evaluation Report](reports/evaluation-cdm-v1.md)

---

## 10. License

Licensed under the MIT License. See [LICENSE](LICENSE) for details.
=======
# Orbit-Ops
>>>>>>> ad7b7ea59ca1b0f7dee9122763426c811f44312c
