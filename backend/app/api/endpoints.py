"""
VendorPulse - API routes.

GET   /api/health
GET   /api/zones
GET   /api/scenarios
GET   /api/predictions?scenario=<id>          live by default
GET   /api/predictions/{zone_id}?scenario=<id>
POST  /api/pipeline/refresh                   clear caches and re-ingest
POST  /api/dispatch/authorize                 (sign-in required)
GET   /api/dispatches                         (sign-in required)
PATCH /api/dispatches/{dispatch_id}           (sign-in required) AUTHORIZED -> DISPATCHED -> COMPLETED / CANCELLED
GET   /api/evaluation
"""

import json
import os
import threading
import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from data_pipeline.normalizer import DataPipelineNormalizer
from data_pipeline.scenarios import list_scenarios
from data_pipeline.zones import COLOMBO_COMMERCIAL_ZONES
from ml_engine.inference import RiskPredictor

from ..core.database import InvalidTransition, db_client
from .auth import current_user
from ..models.schemas import (
    BenchmarkEvaluationSchema,
    BridgeDispatchRequest,
    BridgeDispatchResponse,
    DispatchStatusUpdate,
    PredictionsResponse,
    RiskPredictionSchema,
    ScenarioSchema,
    ZoneSchema,
)

router = APIRouter(prefix="/api", tags=["VendorPulse"])

PREDICTION_CACHE_TTL = 10 * 60
REFRESH_COOLDOWN_SECONDS = 60
EVAL_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "..", "ml_engine", "evaluation", "evaluation_results.json")
STATUS_ORDER = {"CRITICAL": 0, "HIGH_RISK": 1, "MONITOR": 2}

_normalizer = DataPipelineNormalizer()
_predictor = RiskPredictor()
_cache: Dict[str, Any] = {}
_cache_lock = threading.Lock()


def compute_predictions(scenario: Optional[str] = None, force: bool = False) -> Dict[str, Any]:
    key = scenario or "__live__"
    with _cache_lock:
        hit = _cache.get(key)
        if hit and not force and time.time() - hit[0] < PREDICTION_CACHE_TTL:
            return hit[1]
    try:
        ctx = _normalizer.build_context(scenario)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown scenario '{scenario}'")

    zones = [_predictor.predict_zone(zs, ctx["degraded"]) for zs in ctx["zones"]]
    zones.sort(key=lambda z: (STATUS_ORDER[z["status"]], -z["collapse_probability"]))
    payload = {
        "mode": ctx["mode"],
        "scenario": ctx["scenario"],
        "generated_at": ctx["generated_at"],
        "degraded": ctx["degraded"],
        "sources": ctx["sources"],
        "weather": ctx["weather"],
        "zones": zones,
    }
    db_client.log_predictions(zones, ctx["mode"])
    with _cache_lock:
        _cache[key] = (time.time(), payload)
    return payload


@router.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "VendorPulse Intelligence Core",
        "version": "2.2.0",
        "database": db_client.backend_name,
        "model": "Multi-horizon quantile network (NumPy inference)",
    }


@router.get("/zones", response_model=List[ZoneSchema])
def list_zones():
    return [{
        "id": z["zone_id"], "block_code": z["block_code"], "name": z["name"], "district": z["district"],
        "lat": z["coordinates"]["lat"], "lon": z["coordinates"]["lon"], "registered_vendors": z["registered_vendors"],
        "daily_volume_lkr": z["daily_volume_lkr"], "baseline_vulnerability": z["baseline_vulnerability_score"],
    } for z in COLOMBO_COMMERCIAL_ZONES]


@router.get("/scenarios", response_model=List[ScenarioSchema])
def get_scenarios():
    return list_scenarios()


@router.get("/predictions", response_model=PredictionsResponse)
def get_predictions(scenario: Optional[str] = Query(None, description="Scenario id; omit for live data")):
    return compute_predictions(scenario)


@router.get("/predictions/{zone_id}", response_model=RiskPredictionSchema)
def get_zone_prediction(zone_id: str, scenario: Optional[str] = None):
    match = next((z for z in compute_predictions(scenario)["zones"] if z["zone_id"] == zone_id), None)
    if not match:
        raise HTTPException(status_code=404, detail=f"Zone '{zone_id}' not found")
    return match


_last_refresh: Dict[str, float] = {}


@router.post("/pipeline/refresh", response_model=PredictionsResponse)
def refresh_pipeline(scenario: Optional[str] = None, user: Dict[str, Any] = Depends(current_user)):
    """Clears weather/news/prediction caches and recomputes (sign-in required, at most once a minute)."""
    key = scenario or "__live__"
    if time.time() - _last_refresh.get(key, 0) < REFRESH_COOLDOWN_SECONDS:
        return compute_predictions(scenario)  # recently refreshed: serve the fresh cache
    _last_refresh[key] = time.time()
    return force_refresh(scenario)


def force_refresh(scenario: Optional[str] = None) -> Dict[str, Any]:
    """Internal: clear caches and recompute (used by the scheduler and the refresh endpoint)."""
    _normalizer.weather._cache_time = 0
    _normalizer.news._cache_time = 0
    return compute_predictions(scenario, force=True)


@router.post("/dispatch/authorize", response_model=BridgeDispatchResponse)
def authorize_bridge_deployment(payload: BridgeDispatchRequest, user: Dict[str, Any] = Depends(current_user)):
    pred = get_zone_prediction(payload.zone_id, payload.scenario)
    vendors = payload.vendors_count or pred["registered_vendors"]
    capital = payload.capital_authorized_lkr if payload.capital_authorized_lkr is not None else pred["capital_required_lkr"]
    if capital <= 0:
        raise HTTPException(status_code=422, detail="Capital must be positive. This zone has no recommended bridge amount; enter one explicitly.")

    record = db_client.create_dispatch({
        "zone_id": pred["zone_id"],
        "block_code": pred["block_code"],
        "coordinator_name": user["name"],
        "created_by": user["id"],
        "vendors_count": vendors,
        "capital_authorized_lkr": capital,
        "mode": "scenario" if payload.scenario else "live",
        "action_window_expires_at": pred["collapse_expected_at"],
        "notes": payload.notes,
    })
    return {**record, "message": f"Bridge liquidity of Rs {capital:,.0f} authorized for {vendors} vendors in block {pred['block_code']}."}


@router.get("/dispatches", response_model=List[BridgeDispatchResponse])
def list_dispatches(user: Dict[str, Any] = Depends(current_user)):
    return db_client.list_dispatches()


@router.patch("/dispatches/{dispatch_id}", response_model=BridgeDispatchResponse)
def update_dispatch(dispatch_id: str, body: DispatchStatusUpdate, user: Dict[str, Any] = Depends(current_user)):
    try:
        updated = db_client.update_dispatch_status(dispatch_id, body.status)
    except InvalidTransition as e:
        raise HTTPException(status_code=409, detail=str(e))
    if updated is None:
        raise HTTPException(status_code=404, detail=f"Dispatch '{dispatch_id}' not found")
    return updated


@router.get("/evaluation", response_model=List[BenchmarkEvaluationSchema])
def get_model_benchmarks():
    if not os.path.exists(EVAL_FILE):
        raise HTTPException(status_code=503, detail="Benchmarks not generated. Run `python -m ml_engine.evaluation.evaluate_models`.")
    with open(EVAL_FILE, "r", encoding="utf-8") as f:
        return json.load(f)
