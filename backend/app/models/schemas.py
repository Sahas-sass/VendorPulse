"""
VendorPulse - Pydantic request & response schemas.
"""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class ZoneSchema(BaseModel):
    id: str
    block_code: str
    name: str
    district: str
    lat: float
    lon: float
    registered_vendors: int
    daily_volume_lkr: float
    baseline_vulnerability: float


class RiskDriver(BaseModel):
    id: str
    factor: str  # rain | transit | closures | news | none
    title: str
    subtext: str
    impact_pts: float = Field(description="Drop in collapse probability (percentage points) if this signal were normal")


class Evidence(BaseModel):
    source: str
    headline: str
    published_at: str = ""
    url: str = ""
    categories: List[str] = []


class HorizonForecast(BaseModel):
    date: str
    impact_at: str
    hours_until: float
    rain_mm: float
    condition: str
    collapse_probability: float
    p50_drop: float
    p90_drop: float
    status: str


class RiskPredictionSchema(BaseModel):
    zone_id: str
    block_code: str
    name: str
    district: str
    lat: float
    lon: float
    status: Literal["MONITOR", "HIGH_RISK", "CRITICAL"]
    collapse_probability: float = Field(description="Percentage, 0-100")
    p50_risk: float = Field(description="Median predicted foot-traffic drop (0-1)")
    p90_risk: float = Field(description="90th percentile predicted foot-traffic drop (0-1)")
    confidence_score: float
    forecast_window_hours: int
    time_to_collapse_hours: int
    collapse_expected_at: str
    registered_vendors: int
    bridge_per_vendor_lkr: float
    capital_required_lkr: float
    risk_drivers: List[RiskDriver]
    evidence: List[Evidence]
    horizons: List[HorizonForecast]


class ScenarioRef(BaseModel):
    id: str
    title: str


class PredictionsResponse(BaseModel):
    mode: Literal["live", "scenario"]
    scenario: Optional[ScenarioRef]
    generated_at: str
    degraded: bool = Field(description="True when live weather could not be fetched")
    sources: Dict[str, str]
    weather: Dict[str, Any]
    zones: List[RiskPredictionSchema]


class ScenarioSchema(BaseModel):
    id: str
    title: str
    description: str


class BridgeDispatchRequest(BaseModel):
    zone_id: str
    vendors_count: Optional[int] = Field(None, ge=1, le=5000, description="Defaults to the zone's registered vendors")
    capital_authorized_lkr: Optional[float] = Field(None, gt=0, le=50_000_000, description="Defaults to the model's recommended amount (max Rs 50M)")
    scenario: Optional[str] = Field(None, max_length=64, description="Scenario the decision was made under, if any")
    notes: Optional[str] = Field(None, max_length=500)


class BridgeDispatchResponse(BaseModel):
    id: str
    zone_id: str
    block_code: Optional[str]
    coordinator_name: str
    vendors_count: int
    capital_authorized_lkr: float
    status: str
    mode: str
    action_window_expires_at: Optional[str]
    created_at: str
    updated_at: str
    notes: Optional[str]
    created_by: Optional[str] = None
    message: Optional[str] = None


class DispatchStatusUpdate(BaseModel):
    status: Literal["DISPATCHED", "COMPLETED", "CANCELLED"]


class BenchmarkEvaluationSchema(BaseModel):
    model_name: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    false_positive_rate: float
    p50_quantile_loss: float
    p90_quantile_loss: float
