"""FastAPI routes for backtest evaluation metrics and trade-off curves."""

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter

from mg_core.config import get_settings
from mg_core.pipeline import run_evaluate

router = APIRouter(prefix="/api/v1/backtest", tags=["backtest"])
settings = get_settings()


@router.get("", response_model=dict[str, Any])
async def get_backtest_summary():
    """Retrieve historical backtest summary comparing model against baseline."""
    results_file = Path(settings.REPORTS_DIR) / "figures" / "backtest_results.json"
    
    if not results_file.exists():
        # Run evaluation synchronously to generate results
        res = run_evaluate()
        return res

    with open(results_file, "r") as f:
        data = json.load(f)

    return data
