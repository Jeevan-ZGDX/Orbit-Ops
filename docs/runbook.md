# ManeuverGate Operational Runbook

## 1. Daily Operations & Routine Checks

### Service Health
Check API liveness:
```bash
curl -f http://localhost:8000/api/v1/health
```

### Audit Trail Verification
Verify that the append-only cryptographic ledger has suffered zero tampering:
```bash
PYTHONPATH=backend/src backend/.venv/bin/python backend/src/mg_cli.py audit verify
```

## 2. Re-running the Data Pipeline
When new CDMs or updated datasets arrive:
```bash
make pipeline
```
This automatically runs:
1. `make ingest`: Validates incoming CDMs and logs schema rejections.
2. `make features`: Constructs leak-free feature vectors (cutoff $\ge 2.0$ days).
3. `make train`: Trains baseline and LightGBM models with class weights.
4. `make calibrate`: Calibrates probability distributions.
5. `make evaluate`: Generates head-to-head backtest metrics and trade-off curves.

## 3. Responding to Stale Data Alerts
If the dashboard shows **"Data unavailable"** (HTTP 503):
1. Check when the latest CDM was received for that conjunction event.
2. If older than 12 hours, request an immediate sensor tasking / radar tracking pass.
3. Once fresh tracking is ingested, the system automatically lifts the suspension.

## 4. Rollback Procedure
To roll back to an earlier model artifact:
1. Update `MODEL_DIR` or the model version in `.env`.
2. Restart backend: `make dev-api`.
