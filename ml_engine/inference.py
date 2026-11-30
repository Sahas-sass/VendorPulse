"""
VendorPulse - Runtime risk predictor (NumPy only).

For every zone it scores the next three trading days, picks the headline horizon, sizes the
bridge loan, and explains the prediction by occlusion: each signal group (rain, transit
stoppages, road closures, civic news) is reset to a normal-day value and the drop in collapse
probability is reported as that signal's contribution, in percentage points.
"""

from datetime import date
from typing import Any, Dict, List

import numpy as np

from data_pipeline.normalizer import horizon_features
from .models.numpy_inference import INPUT_FEATURES, NumpyRiskNet

CRITICAL_THRESHOLD = 0.75
HIGH_RISK_THRESHOLD = 0.45
NORMAL_RAIN_MM = 2.0
BRIDGE_COVER_DAYS = 2           # loan covers the expected lost turnover for two trading days
MIN_DRIVER_IMPACT_PTS = 1.0


def status_for(prob: float) -> str:
    if prob >= CRITICAL_THRESHOLD:
        return "CRITICAL"
    if prob >= HIGH_RISK_THRESHOLD:
        return "HIGH_RISK"
    return "MONITOR"


class RiskPredictor:
    def __init__(self):
        self.net = NumpyRiskNet()

    def _score(self, feature_dicts: List[Dict[str, float]]):
        x = np.array([[f[k] for k in INPUT_FEATURES] for f in feature_dicts], dtype=np.float64)
        q, p = self.net.forward(x)
        return q, p

    def predict_zone(self, zs: Dict[str, Any], degraded: bool = False) -> Dict[str, Any]:
        zone = zs["zone"]
        q, p = self._score([h["features"] for h in zs["horizons"]])

        horizons = []
        for i, h in enumerate(zs["horizons"]):
            horizons.append({
                "date": h["date"],
                "impact_at": h["impact_at"],
                "hours_until": h["hours_until"],
                "rain_mm": h["rain_mm"],
                "condition": h["condition"],
                "collapse_probability": round(float(p[i]) * 100, 1),
                "p50_drop": round(float(q[i, 0]), 3),
                "p90_drop": round(float(q[i, 1]), 3),
                "status": status_for(float(p[i])),
            })

        # Headline = earliest horizon at HIGH_RISK or worse, else the riskiest horizon
        flagged = [i for i, h in enumerate(horizons) if h["status"] != "MONITOR"]
        hi = flagged[0] if flagged else int(np.argmax(p))
        head = horizons[hi]
        prob = float(p[hi])

        per_vendor_turnover = zone["daily_volume_lkr"] / max(1, zone["registered_vendors"])
        # No bridge capital is recommended for zones that stay in MONITOR
        per_vendor_bridge = 0.0 if head["status"] == "MONITOR" else round(per_vendor_turnover * head["p50_drop"] * BRIDGE_COVER_DAYS, -3)
        # A synthetic-data model should never claim near-100% certainty
        certainty = min(0.95, max(prob, 1 - prob)) * (0.7 if degraded else 1.0)

        return {
            "zone_id": zone["zone_id"],
            "block_code": zone["block_code"],
            "name": zone["name"],
            "district": zone["district"],
            "lat": zone["coordinates"]["lat"],
            "lon": zone["coordinates"]["lon"],
            "status": head["status"],
            "collapse_probability": head["collapse_probability"],
            "p50_risk": head["p50_drop"],
            "p90_risk": head["p90_drop"],
            "confidence_score": round(certainty, 2),
            "forecast_window_hours": int(round(head["hours_until"])),
            "time_to_collapse_hours": int(round(head["hours_until"])),
            "collapse_expected_at": head["impact_at"],
            "registered_vendors": zone["registered_vendors"],
            "bridge_per_vendor_lkr": per_vendor_bridge,
            "capital_required_lkr": per_vendor_bridge * zone["registered_vendors"],
            "risk_drivers": self._explain(zs, hi, prob),
            "evidence": zs["news"],
            "horizons": horizons,
        }

    def _explain(self, zs: Dict[str, Any], hi: int, base_prob: float) -> List[Dict[str, Any]]:
        zone, h = zs["zone"], zs["horizons"][hi]
        day = date.fromisoformat(h["date"])
        rain, sus, clo, nlp = h["rain_mm"], zs["suspensions"], zs["closures"], zs["nlp_severity"]

        variants = {
            "rain": horizon_features(zone, day, min(rain, NORMAL_RAIN_MM), sus, clo, nlp),
            "transit": horizon_features(zone, day, rain, [], clo, nlp),
            "closures": horizon_features(zone, day, rain, sus, [], nlp),
            "news": horizon_features(zone, day, rain, sus, clo, 0.0),
        }
        _, probs = self._score(list(variants.values()))
        impact = {k: round((base_prob - float(pv)) * 100, 1) for k, pv in zip(variants, probs)}

        weekday = day.strftime("%A")
        headlines = [n["headline"] for n in zs["news"]]
        candidates = {
            "rain": (f"{rain:.0f} mm rain forecast for {weekday}", f"{h['condition']} expected at {zone['name']}"),
            "transit": (sus[0] + (f" (+{len(sus) - 1} more)" if len(sus) > 1 else "") if sus else "", "Feeder transit into the market is cut"),
            "closures": (clo[0] + (f" (+{len(clo) - 1} more)" if len(clo) > 1 else "") if clo else "", "Access to stalls is obstructed"),
            "news": (f"{len(headlines)} civic alert(s) for this zone" if headlines else "", headlines[0][:90] if headlines else ""),
        }

        drivers = []
        for factor, pts in sorted(impact.items(), key=lambda kv: -kv[1]):
            title, sub = candidates[factor]
            if pts >= MIN_DRIVER_IMPACT_PTS and title:
                drivers.append({"factor": factor, "title": title, "subtext": f"{sub} · +{pts:.0f} pts risk", "impact_pts": pts})
        for i, d in enumerate(drivers, 1):
            d["id"] = f"{i:02d}"
        if not drivers:
            drivers = [{"id": "01", "factor": "none", "title": "No significant disruption signals",
                        "subtext": "Normal operating conditions expected", "impact_pts": 0.0}]
        return drivers
