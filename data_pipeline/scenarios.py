"""
VendorPulse - Scenario Simulator.

Scenarios replace the live weather/news inputs with a scripted situation so coordinators
(and judges) can see how the system reacts to a disruption that is not happening right now.
The model, explanations and dispatch workflow are exactly the same as in live mode; only the
inputs differ. Every response produced from a scenario is labelled `mode = "scenario"`.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

COLOMBO_TZ = timezone(timedelta(hours=5, minutes=30))

_FLOOD_STRIKE_NEWS = [
    {
        "source": "Scenario bulletin",
        "headline": "Incessant rains cause heavy flooding and drainage overflow along Bodhiraja Mawatha in Pettah",
        "summary": "Pedestrian movement and street commercial activity severely obstructed as primary drainage overflows across Pettah Central Market.",
    },
    {
        "source": "Scenario bulletin",
        "headline": "Bus Route 138 suspended indefinitely following driver union dispute in Pettah",
        "summary": "Private bus operators on Route 138 (Maharagama - Pettah) halt operations; private bus strike expected to continue.",
    },
    {
        "source": "Scenario bulletin",
        "headline": "Severe waterlogging around Maradana Technical Junction; traffic diverted on Sri Sangaraja Mawatha",
        "summary": "Vehicles moving at crawling speeds. Informal market stalls near Technical Junction forced to close early.",
    },
    {
        "source": "Scenario bulletin",
        "headline": "Supply trucks stranded near Maligawatta vegetable market due to canal overflow",
        "summary": "Wholesale delivery halted; perishables blocked for street vendors.",
    },
]

_STRIKE_NEWS = [
    {
        "source": "Scenario bulletin",
        "headline": "Island-wide private bus strike: Route 138, Route 120 and Route 154 halted operations into Pettah",
        "summary": "Commuters stranded at the Pettah central bus stand as private bus strike enters second day.",
    },
    {
        "source": "Scenario bulletin",
        "headline": "Railway strike: Fort Railway Station commuter services cancelled",
        "summary": "Strike action by station masters leaves Colombo Fort commuter platforms empty.",
    },
    {
        "source": "Scenario bulletin",
        "headline": "Route 103 suspended as bus strike spreads to Maradana",
        "summary": "Private bus strike halts services through Technical Junction.",
    },
]

SCENARIOS: Dict[str, Dict[str, Any]] = {
    "monsoon_flood_strike": {
        "title": "Inter-monsoon flash flood + Route 138 strike",
        "description": "Heavy convective rain peaking in 48h while a bus strike cuts Pettah's feeder routes.",
        "daily_rain_mm": [12.0, 28.0, 78.0, 41.0],  # today, +1, +2, +3
        "observed_24h_mm": 22.0,
        "news": _FLOOD_STRIKE_NEWS,
    },
    "moderate_rain": {
        "title": "Moderate rain only",
        "description": "44 mm of rain in 48h and nothing else. Compare with the next scenario.",
        "daily_rain_mm": [5.0, 8.0, 44.0, 10.0],
        "observed_24h_mm": 4.0,
        "news": [],
    },
    "moderate_rain_strike": {
        "title": "Moderate rain + bus strike (compounding)",
        "description": "The same 44 mm of rain, but a bus strike hits Pettah, Fort and Maradana. Neither alone collapses trade; together they do.",
        "daily_rain_mm": [5.0, 8.0, 44.0, 10.0],
        "observed_24h_mm": 4.0,
        "news": _STRIKE_NEWS,
    },
    "normal_day": {
        "title": "Normal trading week",
        "description": "Light showers, no civic disruptions. Everything should stay in MONITOR.",
        "daily_rain_mm": [3.0, 4.0, 2.0, 5.0],
        "observed_24h_mm": 2.0,
        "news": [],
    },
}


def list_scenarios() -> List[Dict[str, str]]:
    return [{"id": k, "title": v["title"], "description": v["description"]} for k, v in SCENARIOS.items()]


def get_scenario(scenario_id: str) -> Optional[Dict[str, Any]]:
    return SCENARIOS.get(scenario_id)


def scenario_weather(scenario: Dict[str, Any]) -> Dict[str, Any]:
    today = datetime.now(COLOMBO_TZ).date()
    return {
        "source": "scenario",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "degraded": False,
        "observed_24h_mm": scenario["observed_24h_mm"],
        "daily": [
            {
                "date": (today + timedelta(days=i)).isoformat(),
                "precipitation_mm": mm,
                "rain_probability": 90 if mm > 20 else 40,
                "condition": "Thunderstorm" if mm > 50 else "Rain" if mm > 10 else "Showers",
            }
            for i, mm in enumerate(scenario["daily_rain_mm"])
        ],
    }
