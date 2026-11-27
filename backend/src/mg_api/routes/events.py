"""FastAPI endpoints for event triage, risk histories, recommendations, and actions."""

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from mg_api.schemas import (
    CDMHistoryItem,
    DriverContribution,
    EventHistoryResponse,
    EventListResponse,
    EventSummary,
    OperatorActionRequest,
    OperatorActionResponse,
    RecommendationResponse,
    SimulateRequest,
)
from mg_core.cdm import CDMRecord
from mg_core.config import get_settings
from mg_core.decision import DecisionInputs, evaluate_wait_or_act
from mg_core.features import extract_features_for_event
from mg_core.models import ManeuverGateModel
from mg_db.models import (
    CDMDB,
    EventDB,
    OperatorActionDB,
    RecommendationDB,
)
from mg_db.repositories import AuditRepository
from mg_db.session import get_async_db

router = APIRouter(prefix="/api/v1/events", tags=["events"])
settings = get_settings()

_cached_model: ManeuverGateModel | None = None


def get_model() -> ManeuverGateModel:
    global _cached_model
    if _cached_model is None:
        model_path = Path(settings.MODEL_DIR) / "lgbm-v1" / "1.0.0"
        if model_path.exists():
            _cached_model = ManeuverGateModel.load(str(model_path))
        else:
            _cached_model = ManeuverGateModel(
                name="lgbm-v1",
                version="1.0.0",
                dataset_version=settings.DATASET_VERSION,
                danger_threshold=settings.DANGER_THRESHOLD,
            )
    return _cached_model


@router.get("", response_model=EventListResponse)
async def list_events(
    recommendation: str | None = Query(None, description="Filter by ACT or WAIT"),
    confidence: str | None = Query(None, description="Filter by High, Medium, or Low"),
    limit: int = Query(50, ge=1, le=200),
    cursor: str | None = Query(None),
    db: AsyncSession = Depends(get_async_db),
):
    """List conjunction events ordered by urgency (hours to TCA)."""
    now = datetime.now(UTC)
    fetch_limit = limit * 20 if (recommendation or confidence) else limit
    stmt = select(EventDB).order_by(EventDB.tca.asc()).limit(fetch_limit)
    result = await db.execute(stmt)
    db_events = result.scalars().all()

    items: list[EventSummary] = []
    for ev in db_events:
        if len(items) >= limit:
            break
        # Fetch CDMs for this event
        c_stmt = select(CDMDB).filter_by(event_id=ev.event_id).order_by(CDMDB.creation_time.asc())
        c_res = await db.execute(c_stmt)
        cdms = c_res.scalars().all()

        if not cdms:
            continue

        latest_cdm = cdms[-1]
        
        # Calculate freshness
        last_time = latest_cdm.creation_time
        if last_time.tzinfo is None:
            last_time = last_time.replace(tzinfo=UTC)
        freshness_hours = max(0.0, (now - last_time).total_seconds() / 3600.0)
        is_stale = freshness_hours > settings.DATA_STALE_HOURS

        # Fetch latest stored recommendation if available
        rec_stmt = (
            select(RecommendationDB)
            .filter_by(event_id=ev.event_id)
            .order_by(desc(RecommendationDB.created_at))
            .limit(1)
        )
        rec_res = await db.execute(rec_stmt)
        rec_db = rec_res.scalar_one_or_none()

        rec_str = rec_db.recommendation if rec_db else ("ACT" if latest_cdm.risk >= settings.DANGER_THRESHOLD else "WAIT")
        conf_str = rec_db.confidence if rec_db else "Medium"

        if recommendation and rec_str.upper() != recommendation.upper():
            continue
        if confidence and conf_str.lower() != confidence.lower():
            continue

        ev_tca = ev.tca
        if ev_tca.tzinfo is None:
            ev_tca = ev_tca.replace(tzinfo=UTC)
        hours_to_tca = max(0.0, (ev_tca - now).total_seconds() / 3600.0)

        items.append(
            EventSummary(
                event_id=ev.event_id,
                mission_id=ev.mission_id,
                object_type=ev.object_type,
                tca=ev_tca,
                hours_to_tca=round(hours_to_tca, 1),
                latest_risk=round(latest_cdm.risk, 4),
                recommendation=rec_str,
                confidence=conf_str,
                data_freshness_hours=round(freshness_hours, 1),
                is_stale=is_stale,
                cdm_count=len(cdms),
            )
        )

    return EventListResponse(events=items, total=len(items), cursor=None)


@router.get("/{event_id}/history", response_model=EventHistoryResponse)
async def get_event_history(
    event_id: str,
    db: AsyncSession = Depends(get_async_db),
):
    """Retrieve full CDM time-series history for the replay slider and risk charts."""
    ev_res = await db.execute(select(EventDB).filter_by(event_id=event_id))
    event = ev_res.scalar_one_or_none()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "EVENT_NOT_FOUND", "message": f"Event {event_id} not found."}},
        )

    c_res = await db.execute(
        select(CDMDB).filter_by(event_id=event_id).order_by(CDMDB.creation_time.asc())
    )
    cdms = c_res.scalars().all()

    items = [
        CDMHistoryItem(
            cdm_id=c.cdm_id,
            creation_time=c.creation_time,
            time_to_tca=round(c.time_to_tca, 3),
            miss_distance=round(c.miss_distance, 2),
            relative_speed=round(c.relative_speed, 1),
            risk=round(c.risk, 4),
            max_risk_estimate=round(c.payload.get("max_risk_estimate", c.risk), 4) if c.payload else c.risk,
        )
        for c in cdms
    ]

    tca = event.tca.replace(tzinfo=UTC) if event.tca.tzinfo is None else event.tca

    return EventHistoryResponse(
        event_id=event.event_id,
        tca=tca,
        danger_threshold=settings.DANGER_THRESHOLD,
        cutoff_days=settings.CUTOFF_DAYS,
        cdms=items,
    )


async def compute_recommendation_for_event(
    event_id: str,
    db: AsyncSession,
    as_of: datetime | None = None,
    force_stale: bool = False,
) -> RecommendationResponse:
    ev_res = await db.execute(select(EventDB).filter_by(event_id=event_id))
    event = ev_res.scalar_one_or_none()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "EVENT_NOT_FOUND", "message": f"Event {event_id} not found."}},
        )

    c_res = await db.execute(
        select(CDMDB).filter_by(event_id=event_id).order_by(CDMDB.creation_time.asc())
    )
    all_cdms = c_res.scalars().all()
    if not all_cdms:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": {"code": "NO_CDMS_FOUND", "message": "No CDM records for event."}},
        )

    if as_of:
        if as_of.tzinfo is None:
            as_of = as_of.replace(tzinfo=UTC)
        filtered_cdms = [c for c in all_cdms if c.creation_time.replace(tzinfo=UTC) <= as_of]
    else:
        as_of = all_cdms[-1].creation_time
        if as_of.tzinfo is None:
            as_of = as_of.replace(tzinfo=UTC)
        filtered_cdms = all_cdms

    if not filtered_cdms:
        filtered_cdms = [all_cdms[0]]

    latest_cdm = filtered_cdms[-1]
    last_cdm_time = latest_cdm.creation_time
    if last_cdm_time.tzinfo is None:
        last_cdm_time = last_cdm_time.replace(tzinfo=UTC)

    hours_since_last = max(0.0, (as_of - last_cdm_time).total_seconds() / 3600.0)
    if force_stale:
        hours_since_last = settings.DATA_STALE_HOURS + 5.0

    if hours_since_last > settings.DATA_STALE_HOURS:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": {
                    "code": "DATA_UNAVAILABLE",
                    "message": "Latest CDM is older than the freshness threshold.",
                    "details": {
                        "last_cdm_at": last_cdm_time.isoformat(),
                        "threshold_hours": settings.DATA_STALE_HOURS,
                        "hours_since_last_cdm": round(hours_since_last, 1),
                    },
                }
            },
        )

    domain_cdms = [
        CDMRecord(
            event_id=c.event_id,
            cdm_id=c.cdm_id,
            creation_time=c.creation_time,
            time_to_tca=c.time_to_tca,
            miss_distance=c.miss_distance,
            relative_speed=c.relative_speed,
            risk=c.risk,
            max_risk_estimate=c.payload.get("max_risk_estimate", c.risk) if c.payload else c.risk,
            mission_id=c.payload.get("mission_id", event.mission_id) if c.payload else event.mission_id,
            c_object_type=c.payload.get("c_object_type", event.object_type) if c.payload else event.object_type,
            c_sigma_r=c.payload.get("c_sigma_r", 10.0) if c.payload else 10.0,
            c_sigma_t=c.payload.get("c_sigma_t", 50.0) if c.payload else 50.0,
            c_sigma_n=c.payload.get("c_sigma_n", 20.0) if c.payload else 20.0,
        )
        for c in filtered_cdms
    ]

    feat_row = extract_features_for_event(
        domain_cdms,
        cutoff_days=settings.CUTOFF_DAYS,
        danger_threshold=settings.DANGER_THRESHOLD,
    )

    model = get_model()
    if feat_row is not None:
        p_now = float(model.predict_proba([feat_row])[0])
        drivers = [DriverContribution(**d) for d in model.explain_prediction(feat_row)]
        risk_trend = feat_row.features.get("risk_trend", 0.0)
    else:
        p_now = 0.8 if latest_cdm.risk >= settings.DANGER_THRESHOLD else 0.05
        drivers = [DriverContribution(feature="latest_risk", contribution=0.8)]
        risk_trend = 0.0

    p_next = float(np_clip(p_now + (0.05 if risk_trend > 0 else -0.05), 0.0, 1.0))
    p_spike = min(0.95, max(0.0, p_now * (0.015 if risk_trend > 0 else 0.01)))

    event_tca = event.tca.replace(tzinfo=UTC) if event.tca.tzinfo is None else event.tca
    hours_to_tca = max(0.0, (event_tca - as_of).total_seconds() / 3600.0)
    hours_to_deadline = max(0.0, hours_to_tca - 24.0)

    dec = evaluate_wait_or_act(
        DecisionInputs(
            p_dangerous_now=p_now,
            p_dangerous_next=p_next,
            p_spike_before_deadline=p_spike,
            fuel_cost=settings.COST_FUEL_VALUE,
            satellite_value=settings.COST_SATELLITE_VALUE,
            hours_to_deadline=hours_to_deadline if hours_to_deadline > 0 else 6.0,
            hours_to_next_cdm=6.0,
            hours_since_last_cdm=hours_since_last,
            data_stale_hours=settings.DATA_STALE_HOURS,
            high_risk_threshold=settings.HIGH_RISK_THRESHOLD,
            drivers=[d.model_dump() for d in drivers],
            last_cdm_time=last_cdm_time,
        )
    )

    return RecommendationResponse(
        event_id=event.event_id,
        as_of=as_of,
        recommendation=dec.recommendation,
        confidence=dec.confidence,
        expected_saving_fuel=dec.expected_saving_fuel,
        risk_accepted=dec.risk_accepted,
        next_cdm_eta=dec.next_cdm_eta,
        drivers=drivers,
        reason_codes=dec.reason_codes,
        data_as_of=as_of,
        last_cdm_at=last_cdm_time,
        model_version=f"{model.name}-{model.version}",
        dataset_version=settings.DATASET_VERSION,
        cost_act=dec.cost_act,
        cost_wait=dec.cost_wait,
    )


@router.get("/{event_id}/recommendation", response_model=RecommendationResponse)
async def get_event_recommendation(
    event_id: str,
    as_of: datetime | None = Query(None, description="Evaluation point in time for replay"),
    force_stale: bool = Query(False, description="Simulate stale data condition"),
    db: AsyncSession = Depends(get_async_db),
):
    """Compute Wait-or-Act recommendation as of a specific replay time."""
    return await compute_recommendation_for_event(
        event_id=event_id, db=db, as_of=as_of, force_stale=force_stale
    )


@router.post("/{event_id}/recommendation/simulate", response_model=RecommendationResponse)
async def simulate_recommendation(
    event_id: str,
    req: SimulateRequest,
    db: AsyncSession = Depends(get_async_db),
):
    """What-if simulation: recalculate recommendation with operator-supplied cost parameters."""
    ev_res = await db.execute(select(EventDB).filter_by(event_id=event_id))
    event = ev_res.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    c_res = await db.execute(
        select(CDMDB).filter_by(event_id=event_id).order_by(CDMDB.creation_time.asc())
    )
    all_cdms = c_res.scalars().all()
    if not all_cdms:
        raise HTTPException(status_code=404, detail="No CDMs found")

    as_of = req.as_of or datetime.now(UTC)
    if as_of.tzinfo is None:
        as_of = as_of.replace(tzinfo=UTC)

    filtered_cdms = [c for c in all_cdms if c.creation_time.replace(tzinfo=UTC) <= as_of]
    if not filtered_cdms:
        filtered_cdms = all_cdms

    latest_cdm = filtered_cdms[-1]
    last_cdm_time = latest_cdm.creation_time
    if last_cdm_time.tzinfo is None:
        last_cdm_time = last_cdm_time.replace(tzinfo=UTC)

    hours_since_last = max(0.0, (as_of - last_cdm_time).total_seconds() / 3600.0)

    domain_cdms = [
        CDMRecord(
            event_id=c.event_id,
            cdm_id=c.cdm_id,
            creation_time=c.creation_time,
            time_to_tca=c.time_to_tca,
            miss_distance=c.miss_distance,
            relative_speed=c.relative_speed,
            risk=c.risk,
            max_risk_estimate=c.payload.get("max_risk_estimate", c.risk) if c.payload else c.risk,
            mission_id=event.mission_id,
            c_object_type=event.object_type,
        )
        for c in filtered_cdms
    ]

    feat_row = extract_features_for_event(
        domain_cdms,
        cutoff_days=settings.CUTOFF_DAYS,
        danger_threshold=settings.DANGER_THRESHOLD,
    )
    model = get_model()

    if feat_row is not None:
        p_now = float(model.predict_proba([feat_row])[0])
        drivers = [DriverContribution(**d) for d in model.explain_prediction(feat_row)]
        risk_trend = feat_row.features.get("risk_trend", 0.0)
    else:
        p_now = 0.8 if latest_cdm.risk >= settings.DANGER_THRESHOLD else 0.05
        drivers = [DriverContribution(feature="latest_risk", contribution=0.8)]
        risk_trend = 0.0

    p_next = float(np_clip(p_now + (0.05 if risk_trend > 0 else -0.05), 0.0, 1.0))
    p_spike = min(0.95, max(0.0, p_now * (0.015 if risk_trend > 0 else 0.01)))

    event_tca = event.tca.replace(tzinfo=UTC) if event.tca.tzinfo is None else event.tca
    hours_to_tca = max(0.0, (event_tca - as_of).total_seconds() / 3600.0)
    hours_to_deadline = max(0.0, hours_to_tca - 24.0)

    dec = evaluate_wait_or_act(
        DecisionInputs(
            p_dangerous_now=p_now,
            p_dangerous_next=p_next,
            p_spike_before_deadline=p_spike,
            fuel_cost=req.fuel_cost,
            satellite_value=req.satellite_value,
            hours_to_deadline=hours_to_deadline if hours_to_deadline > 0 else 6.0,
            hours_to_next_cdm=6.0,
            hours_since_last_cdm=hours_since_last,
            data_stale_hours=settings.DATA_STALE_HOURS,
            high_risk_threshold=req.high_risk_threshold or settings.HIGH_RISK_THRESHOLD,
            drivers=[d.model_dump() for d in drivers],
            last_cdm_time=last_cdm_time,
        )
    )

    return RecommendationResponse(
        event_id=event.event_id,
        as_of=as_of,
        recommendation=dec.recommendation,
        confidence=dec.confidence,
        expected_saving_fuel=dec.expected_saving_fuel,
        risk_accepted=dec.risk_accepted,
        next_cdm_eta=dec.next_cdm_eta,
        drivers=drivers,
        reason_codes=dec.reason_codes,
        data_as_of=as_of,
        last_cdm_at=last_cdm_time,
        model_version=f"{model.name}-{model.version}",
        dataset_version=settings.DATASET_VERSION,
        cost_act=dec.cost_act,
        cost_wait=dec.cost_wait,
    )


@router.post("/{event_id}/actions", response_model=OperatorActionResponse)
async def record_operator_action(
    event_id: str,
    req: OperatorActionRequest,
    db: AsyncSession = Depends(get_async_db),
):
    """Record an operator decision (ACT, WAIT, OVERRIDE) in the append-only audit log."""
    ev_res = await db.execute(select(EventDB).filter_by(event_id=event_id))
    event = ev_res.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    # Conflict check (Rule 12.4): if operator was looking at recommendation X but it changed
    current_rec_obj = await compute_recommendation_for_event(event_id, db)
    current_rec = current_rec_obj.recommendation

    if req.expected_recommendation and req.expected_recommendation != current_rec:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": {
                    "code": "RECOMMENDATION_STATE_CONFLICT",
                    "message": f"Recommendation changed from {req.expected_recommendation} to {current_rec}.",
                }
            },
        )

    # Override requires reason (Rule 14.4)
    if req.action == "OVERRIDE" and (not req.reason or len(req.reason.strip()) < 5):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "error": {
                    "code": "OVERRIDE_REASON_REQUIRED",
                    "message": "A written operational justification is required when overriding a recommendation.",
                }
            },
        )

    now_dt = datetime.now(UTC)
    action_id = f"act_{event_id}_{int(now_dt.timestamp())}"

    action_record = OperatorActionDB(
        id=action_id,
        event_id=event_id,
        recommendation_id=req.recommendation_id or f"rec_{event_id}",
        actor=req.actor,
        action=req.action,
        reason=req.reason,
        created_at=now_dt,
    )
    db.add(action_record)

    # Append to cryptographic audit chain
    await AuditRepository.append(
        session=db,
        entity="OPERATOR_ACTION",
        entity_id=action_id,
        event_type=f"OPERATOR_{req.action}",
        payload={
            "action_id": action_id,
            "event_id": event_id,
            "action": req.action,
            "actor": req.actor,
            "reason": req.reason,
            "recommendation_id": req.recommendation_id,
        },
    )
    await db.commit()

    return OperatorActionResponse(
        status="RECORDED",
        action_id=action_id,
        event_id=event_id,
        action=req.action,
        created_at=now_dt,
    )


@router.get("/stream")
async def event_replay_stream():
    """Server-Sent Events stream for live replay demonstrations."""
    async def event_generator():
        for step in range(1, 11):
            await asyncio.sleep(1.0)
            data = {
                "step": step,
                "timestamp": datetime.now(UTC).isoformat(),
                "event": "REPLAY_TICK",
                "message": f"Simulated telemetry tick {step}/10",
            }
            yield {"event": "tick", "data": json.dumps(data)}

    return EventSourceResponse(event_generator())


def np_clip(v: float, low: float, high: float) -> float:
    return max(low, min(high, v))
