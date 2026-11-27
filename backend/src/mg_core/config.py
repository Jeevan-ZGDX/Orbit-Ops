"""Configuration settings for ManeuverGate."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///data/maneuvergate.db"

    # Dataset & Versioning
    CDM_DATASET_PATH: str = "data/raw/esa_cdm_dataset.csv"
    DATASET_VERSION: str = "esa-kelvins-v1"

    # Services
    API_BASE_URL: str = "http://localhost:8000"
    FRONTEND_URL: str = "http://localhost:3000"

    # Decision Engine Parameters
    COST_FUEL_VALUE: float = 1.0  # fuel units per burn
    COST_SATELLITE_VALUE: float = 1000.0  # satellite replacement value
    UNNECESSARY_BURN_PENALTY: float = 1.0  # defaults to fuel cost
    MISSED_EVENT_PENALTY: float = 1000.0  # defaults to satellite value

    # Safety and Override Thresholds
    DANGER_THRESHOLD: float = -6.0  # log10 risk threshold for danger (ESA Pc = 1e-6)
    HIGH_RISK_THRESHOLD: float = 0.50  # probability threshold for forced ACT override
    CUTOFF_DAYS: float = 2.0  # decision cutoff before TCA (days)
    DATA_STALE_HOURS: float = 12.0  # stale data threshold (hours)

    # Storage & Logging
    MODEL_DIR: str = "models"
    REPORTS_DIR: str = "reports"
    PROCESSED_DATA_DIR: str = "data/processed"
    LOG_LEVEL: str = "INFO"

    @field_validator("DATABASE_URL", mode="after")
    @classmethod
    def normalize_sqlite_url(cls, v: str) -> str:
        if "sqlite" in v and "///data/" in v:
            root_db = REPO_ROOT / "data" / v.split("///data/")[-1]
            if root_db.exists():
                driver = v.split(":///")[0]
                return f"{driver}:///{root_db.as_posix()}"
        return v

    @field_validator("MODEL_DIR", mode="after")
    @classmethod
    def normalize_model_dir(cls, v: str) -> str:
        root_models = REPO_ROOT / v
        if root_models.exists() and not Path(v).is_absolute() and not Path(v).exists():
            return root_models.as_posix()
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()
