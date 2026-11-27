"""Integration tests for all FastAPI backend routes."""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from mg_api.main import app
from mg_db.models import CDMDB, DatasetVersionDB, EventDB
from mg_db.session import AsyncSessionLocal, init_db


@pytest.fixture(autouse=True)
async def setup_db():
    await init_db()
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(EventDB).limit(1))
        event = result.scalars().first()
        if not event:
            ds = DatasetVersionDB(
                id="test-ds-v1",
                name="Test Dataset",
                sha256="test-hash",
            )
            session.add(ds)
            await session.flush()

            now = datetime.now(UTC)
            tca = now + timedelta(days=5)
            ev = EventDB(
                event_id="TEST-EV-01",
                mission_id="SAT-01",
                object_type="DEBRIS",
                tca=tca,
                dataset_version_id=ds.id,
            )
            session.add(ev)
            await session.flush()

            cdm1 = CDMDB(
                cdm_id="CDM-TEST-01",
                event_id=ev.event_id,
                creation_time=now - timedelta(days=1),
                time_to_tca=6.0,
                miss_distance=850.0,
                relative_speed=14200.0,
                risk=-5.2,
                payload={"time_to_tca": 6.0, "miss_distance": 850.0, "risk": -5.2},
            )
            cdm2 = CDMDB(
                cdm_id="CDM-TEST-02",
                event_id=ev.event_id,
                creation_time=now,
                time_to_tca=5.0,
                miss_distance=420.0,
                relative_speed=14200.0,
                risk=-4.8,
                payload={"time_to_tca": 5.0, "miss_distance": 420.0, "risk": -4.8},
            )
            session.add_all([cdm1, cdm2])
            await session.commit()


@pytest.mark.asyncio
async def test_health_check():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/health")
        assert res.status_code == 200
        assert res.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_decision_config():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/config/decision")
        assert res.status_code == 200
        data = res.json()
        assert "danger_threshold" in data
        assert "cutoff_days" in data


@pytest.mark.asyncio
async def test_event_lifecycle_and_recommendations():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # List events
        events_res = await client.get("/api/v1/events")
        assert events_res.status_code == 200
        events_data = events_res.json()
        assert "events" in events_data
        assert len(events_data["events"]) > 0

        target_event = events_data["events"][0]["event_id"]

        # History
        hist_res = await client.get(f"/api/v1/events/{target_event}/history")
        assert hist_res.status_code == 200
        hist_data = hist_res.json()
        assert len(hist_data["cdms"]) >= 2

        # Recommendation
        rec_res = await client.get(f"/api/v1/events/{target_event}/recommendation")
        assert rec_res.status_code == 200
        rec_data = rec_res.json()
        assert rec_data["recommendation"] in ["ACT", "WAIT"]
        assert "disclaimer" in rec_data
        assert "confidence" in rec_data
        current_rec = rec_data["recommendation"]

        # Stale data test (Required test 5: stale input produces HTTP 503 and DATA_UNAVAILABLE)
        stale_res = await client.get(f"/api/v1/events/{target_event}/recommendation?force_stale=true")
        assert stale_res.status_code == 503
        stale_body = stale_res.json()
        assert stale_body["error"]["code"] == "DATA_UNAVAILABLE"

        # What-If Simulation
        sim_res = await client.post(
            f"/api/v1/events/{target_event}/recommendation/simulate",
            json={"fuel_cost": 5.0, "satellite_value": 2000.0},
        )
        assert sim_res.status_code == 200
        assert "recommendation" in sim_res.json()

        # Action conflict test (Required test 8: conflicting recommendation returns HTTP 409)
        conflicting_rec = "WAIT" if current_rec == "ACT" else "ACT"
        conflict_res = await client.post(
            f"/api/v1/events/{target_event}/actions",
            json={
                "action": "ACT",
                "expected_recommendation": conflicting_rec,
                "reason": "Test conflict check",
            },
        )
        assert conflict_res.status_code == 409
        assert conflict_res.json()["error"]["code"] == "RECOMMENDATION_STATE_CONFLICT"

        # Action override without reason -> 422
        bad_override_res = await client.post(
            f"/api/v1/events/{target_event}/actions",
            json={"action": "OVERRIDE", "reason": ""},
        )
        assert bad_override_res.status_code == 422

        # Valid action record
        valid_action_res = await client.post(
            f"/api/v1/events/{target_event}/actions",
            json={
                "action": "OVERRIDE",
                "expected_recommendation": current_rec,
                "reason": "Procedural risk acceptance authorized by flight dynamics lead.",
            },
        )
        assert valid_action_res.status_code == 200
        assert valid_action_res.json()["status"] == "RECORDED"


@pytest.mark.asyncio
async def test_backtest_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/backtest")
        assert res.status_code == 200
        data = res.json()
        assert "baseline" in data
        assert "model" in data
        assert "tradeoff_curve" in data


@pytest.mark.asyncio
async def test_audit_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/v1/audit")
        assert res.status_code == 200
        data = res.json()
        assert "records" in data
        assert data["chain_verification"]["valid"] is True
