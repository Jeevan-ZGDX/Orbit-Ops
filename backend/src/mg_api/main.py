"""Main FastAPI application entrypoint for ManeuverGate."""

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from mg_api.routes import audit, backtest, events
from mg_api.schemas import DecisionConfigResponse
from mg_core.config import get_settings
from mg_db.session import init_db

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables on startup
    await init_db()
    yield


app = FastAPI(
    title="ManeuverGate API",
    description="Decision-Support System for Satellite Collision Avoidance (StarForge SW-5)",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.FRONTEND_URL,
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(events.router)
app.include_router(backtest.router)
app.include_router(audit.router)


@app.exception_handler(StarletteHTTPException)
async def custom_http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Ensure consistent error format: { "error": { "code": "...", "message": "...", "details": {} } }"""
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        content = exc.detail
    else:
        content = {
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": str(exc.detail),
                "details": {},
            }
        }
    return JSONResponse(status_code=exc.status_code, content=content)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle 422 request validation errors with standard error shape."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Invalid request parameter values.",
                "details": {"errors": exc.errors()},
            }
        },
    )


@app.get("/api/v1/health")
async def health_check() -> dict[str, Any]:
    """Liveness probe endpoint."""
    return {
        "status": "healthy",
        "service": "ManeuverGate API",
        "version": "1.0.0",
        "dataset_version": settings.DATASET_VERSION,
    }


@app.get("/api/v1/config/decision", response_model=DecisionConfigResponse)
async def get_decision_config():
    """Retrieve decision engine default parameters and safety thresholds."""
    return DecisionConfigResponse(
        danger_threshold=settings.DANGER_THRESHOLD,
        cutoff_days=settings.CUTOFF_DAYS,
        data_stale_hours=settings.DATA_STALE_HOURS,
        high_risk_threshold=settings.HIGH_RISK_THRESHOLD,
        default_fuel_cost=settings.COST_FUEL_VALUE,
        default_satellite_value=settings.COST_SATELLITE_VALUE,
    )
