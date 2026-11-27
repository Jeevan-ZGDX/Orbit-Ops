.PHONY: all ingest features train calibrate evaluate pipeline test dev lint clean help

PYTHON ?= backend/.venv/bin/python
UVICORN ?= backend/.venv/bin/uvicorn
PYTEST ?= backend/.venv/bin/pytest
RUFF ?= backend/.venv/bin/ruff

all: pipeline

ingest:
	PYTHONPATH=backend/src $(PYTHON) -m mg_core.pipeline ingest

features:
	PYTHONPATH=backend/src $(PYTHON) -m mg_core.pipeline features

train:
	PYTHONPATH=backend/src $(PYTHON) -m mg_core.pipeline train

calibrate:
	PYTHONPATH=backend/src $(PYTHON) -m mg_core.pipeline calibrate

evaluate:
	PYTHONPATH=backend/src $(PYTHON) -m mg_core.pipeline evaluate

pipeline: ingest features train calibrate evaluate
	@echo "ManeuverGate pipeline completed successfully!"

test:
	PYTHONPATH=backend/src $(PYTEST) backend/tests -v

lint:
	$(RUFF) check backend/src backend/tests

dev-api:
	PYTHONPATH=backend/src $(UVICORN) mg_api.main:app --host 0.0.0.0 --port 8000 --reload

dev-web:
	cd frontend && npm run dev

dev:
	@echo "Starting ManeuverGate Backend (port 8000) and Next.js Web Dashboard (port 3000)..."
	trap 'kill 0' EXIT; \
	(PYTHONPATH=backend/src $(UVICORN) mg_api.main:app --host 0.0.0.0 --port 8000 --reload) & \
	(cd frontend && npm run dev)

clean:
	rm -rf data/processed/* reports/figures/* backend/.pytest_cache frontend/.next
