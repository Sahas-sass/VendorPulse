"""
VendorPulse - Corridor congestion & transit disruption estimator.

There is no free, real-time traffic feed for Colombo, so corridor state is ESTIMATED from:
  * forecast rainfall (rain-induced slowdowns, using the same relationship the model was
    calibrated on: congestion = 2.0 + rain_mm / 40, +1.5 when a transit stoppage is active)
  * transit suspensions / road closures extracted from news by the NLP layer.

Every estimate is labelled `source = "rain_and_news_estimate"` so the UI can say so honestly.
A scenario may override these values (see data_pipeline/scenarios.py).
"""

from typing import Any, Dict, List

COLOMBO_CORRIDORS = {
    "ZONE-PETTAH-01": {"name": "Olcott Mawatha to Pettah Central", "critical_bus_routes": ["138", "120", "100", "154"]},
    "ZONE-FORT-01": {"name": "Lotus Road to Fort Railway", "critical_bus_routes": ["100", "101", "177"]},
    "ZONE-MALIGAWATTA-01": {"name": "Maradana to Maligawatta Vegetable Market", "critical_bus_routes": ["175", "168"]},
    "ZONE-MARADANA-01": {"name": "Technical Junction to Maradana", "critical_bus_routes": ["103", "138"]},
    "ZONE-KOLLUPITIYA-01": {"name": "Galle Face to Kollupitiya Junction", "critical_bus_routes": ["100", "101"]},
}


def estimate_corridor_state(zone_id: str, rain_mm: float, transit_suspensions: List[str], road_closures: List[str]) -> Dict[str, Any]:
    has_stoppage = bool(transit_suspensions)
    congestion = 2.0 + rain_mm / 40.0 + (1.5 if has_stoppage else 0.0) + 0.3 * len(road_closures)
    congestion = round(min(5.0, max(1.0, congestion)), 2)
    speed_drop = round(min(90.0, max(5.0, (congestion - 1.0) * 18.0)), 1)
    return {
        "zone_id": zone_id,
        "corridor": COLOMBO_CORRIDORS.get(zone_id, {}).get("name", ""),
        "congestion_index": congestion,
        "speed_drop_percent": speed_drop,
        "suspended_routes": transit_suspensions,
        "road_closures": road_closures,
        "source": "rain_and_news_estimate",
    }
