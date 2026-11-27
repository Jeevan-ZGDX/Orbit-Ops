#!/usr/bin/env bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "=== ManeuverGate Local Runner ==="

# 1. Check virtualenv
if [ ! -d "backend/.venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv backend/.venv
    source backend/.venv/bin/activate
    pip install -e backend/.[dev] greenlet
else
    source backend/.venv/bin/activate
fi

# 2. Ensure data pipeline has been run
if [ ! -f "data/maneuvergate.db" ] || [ ! -d "models/lgbm-v1/1.0.0" ]; then
    echo "Running data pipeline..."
    PYTHONPATH=backend/src python -m mg_core.pipeline all
fi

# 3. Clean up any existing listeners on 8000 or 3000
echo "Checking ports..."
fuser -k 8000/tcp 2>/dev/null || true
fuser -k 3000/tcp 2>/dev/null || true
sleep 1

# 4. Start backend
echo "Starting FastAPI backend on port 8000..."
PYTHONPATH=backend/src uvicorn mg_api.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# Wait for backend health
for i in {1..30}; do
    if curl -s http://127.0.0.1:8000/api/v1/health >/dev/null 2>&1; then
        echo "✓ Backend API is ready at http://localhost:8000"
        break
    fi
    sleep 0.5
done

# 5. Start frontend
echo "Starting Next.js dashboard on port 3000..."
cd frontend
trap "kill $BACKEND_PID 2>/dev/null || true" EXIT
npm run dev
