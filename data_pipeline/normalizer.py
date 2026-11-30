"""
VendorPulse - Multi-modal normalizer.

Merges weather, news (NLP) and corridor estimates into per-zone, per-horizon model inputs.
Horizons are the next three trading days (tomorrow, +2, +3), i.e. the 24-72h window in which
a bridge loan can still reach vendors before the disruption.

Works in two modes:
  * live      - real weather (OpenWeatherMap / Open-Meteo) + live RSS news
  * scenario  - scripted inputs from data_pipeline/scenarios.py
"""

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from .nlp.news_scraper import ColomboNewsScraper
from .scenarios import get_scenario, scenario_weather
from .traffic.traffic_monitor import estimate_corridor_state
from .weather.weather_service import WeatherService
from .zones import COLOMBO_COMMERCIAL_ZONES

COLOMBO_TZ = timezone(timedelta(hours=5, minutes=30))
MARKET_OPEN_HOUR = 8  # disruption assumed to bite at market opening on the affected day
HORIZON_DAYS = (1, 2, 3)


def horizon_features(zone: Dict[str, Any], day: date, rain_mm: float, suspensions: List[str],
                     closures: List[str], nlp_severity: float) -> Dict[str, float]:
    """Builds the model input dict for one zone on one day (keys = numpy_inference.INPUT_FEATURES)."""
    corridor = estimate_corridor_state(zone["zone_id"], rain_mm, suspensions, closures)
    speed = corridor["speed_drop_percent"]
    dow = day.weekday()
    return {
        "baseline_vulnerability": zone["baseline_vulnerability_score"],
        # The model was calibrated with same-day rain for both rain inputs
        "rain_observed_past_24h_mm": rain_mm,
        "rain_forecast_48h_mm": rain_mm,
        "traffic_congestion_index": corridor["congestion_index"],
        "traffic_speed_drop_pct": speed,
        "suspended_routes_count": len(suspensions),
        "nlp_civic_severity": nlp_severity,
        "day_of_week": dow,
        "is_weekend": 1 if dow >= 5 else 0,
        "compounded_weather_transit_shock": min(10.0, (rain_mm / 50.0) * (speed / 50.0)),
    }


class DataPipelineNormalizer:
    def __init__(self):
        self.weather = WeatherService()
        self.news = ColomboNewsScraper()

    def build_context(self, scenario_id: Optional[str] = None) -> Dict[str, Any]:
        """Returns {mode, scenario, weather, news, sources, zones: [zone_state...]}."""
        now = datetime.now(COLOMBO_TZ)
        if scenario_id:
            scenario = get_scenario(scenario_id)
            if scenario is None:
                raise KeyError(scenario_id)
            weather = scenario_weather(scenario)
            news = self.news.analyse([{**n, "published_at": "scenario"} for n in scenario["news"]])
            sources = {"weather": "scenario", "news": "scenario", "traffic": "rain_and_news_estimate"}
        else:
            scenario = None
            weather = self.weather.get_forecast()
            news = self.news.fetch_recent_civic_disruptions()
            sources = {
                "weather": weather["source"],
                "news": ", ".join(f"{k}: {v}" for k, v in self.news.last_status.items()) or "not fetched",
                "traffic": "rain_and_news_estimate",
            }

        rain_by_date = {d["date"]: d for d in weather["daily"]}
        zones = []
        for zone in COLOMBO_COMMERCIAL_ZONES:
            zid = zone["zone_id"]
            zone_news = [n for n in news if zid in n["nlp_data"]["matched_zones"]]
            suspensions = list(dict.fromkeys(s for n in zone_news for s in n["nlp_data"]["transit_suspensions"]))
            closures = list(dict.fromkeys(c for n in zone_news for c in n["nlp_data"]["road_closures"]))
            nlp_sev = max((n["nlp_data"]["severity_score"] for n in zone_news), default=0.0)

            horizons = []
            for offset in HORIZON_DAYS:
                day = now.date() + timedelta(days=offset)
                wx = rain_by_date.get(day.isoformat(), {"precipitation_mm": 0.0, "condition": "Unknown"})
                impact_at = datetime(day.year, day.month, day.day, MARKET_OPEN_HOUR, tzinfo=COLOMBO_TZ)
                horizons.append({
                    "date": day.isoformat(),
                    "impact_at": impact_at.isoformat(),
                    "hours_until": round((impact_at - now).total_seconds() / 3600, 1),
                    "rain_mm": wx["precipitation_mm"],
                    "condition": wx["condition"],
                    "features": horizon_features(zone, day, wx["precipitation_mm"], suspensions, closures, nlp_sev),
                })

            zones.append({
                "zone": zone,
                "suspensions": suspensions,
                "closures": closures,
                "nlp_severity": nlp_sev,
                "news": [{"source": n["source"], "headline": n["headline"], "published_at": n.get("published_at", ""),
                          "url": n.get("url", ""), "categories": n["nlp_data"]["detected_categories"]} for n in zone_news],
                "horizons": horizons,
            })

        return {
            "mode": "scenario" if scenario else "live",
            "scenario": {"id": scenario_id, "title": scenario["title"]} if scenario else None,
            "generated_at": now.isoformat(),
            "degraded": weather.get("degraded", False),
            "sources": sources,
            "weather": weather,
            "zones": zones,
        }
