"""
VendorPulse - Weather ingestion for Colombo.

Provider order:
  1. OpenWeatherMap 5-day / 3-hour forecast (if OPENWEATHER_API_KEY is set)
  2. Open-Meteo forecast API (free, no key)
  3. "unavailable" - returns zero rain and flags the data as degraded.

It never fabricates a storm. Demo storms live in data_pipeline/scenarios.py and are always
labelled as scenarios in the API response.

Output shape (consumed by normalizer.py):
{
  "source": "openweathermap" | "open_meteo" | "unavailable",
  "fetched_at": ISO timestamp,
  "degraded": bool,
  "observed_24h_mm": float,          # rain over the last 24h (0 if unknown)
  "daily": [                         # day 0 = today (Asia/Colombo), then up to 3 more days
     {"date": "YYYY-MM-DD", "precipitation_mm": float, "rain_probability": float|None, "condition": str}
  ]
}
"""

import os
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import requests

COLOMBO_COORDS = {"lat": 6.9271, "lon": 79.8612}
COLOMBO_TZ = timezone(timedelta(hours=5, minutes=30))
CACHE_TTL_SECONDS = 30 * 60
HTTP_TIMEOUT = 6

# WMO weather codes -> short label (Open-Meteo)
_WMO = {
    0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast", 45: "Fog", 48: "Fog",
    51: "Drizzle", 53: "Drizzle", 55: "Drizzle", 61: "Light rain", 63: "Rain", 65: "Heavy rain",
    80: "Showers", 81: "Heavy showers", 82: "Violent showers", 95: "Thunderstorm",
    96: "Thunderstorm", 99: "Thunderstorm",
}


def _offline() -> bool:
    return os.getenv("TESTING", "").lower() in ("1", "true", "yes") or os.getenv("VENDORPULSE_OFFLINE", "").lower() in ("1", "true", "yes")


class WeatherService:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = (api_key or os.getenv("OPENWEATHER_API_KEY", "")).strip()
        self._cache: Optional[Dict[str, Any]] = None
        self._cache_time = 0.0

    def get_forecast(self, force_refresh: bool = False) -> Dict[str, Any]:
        if not force_refresh and self._cache and time.time() - self._cache_time < CACHE_TTL_SECONDS:
            return self._cache

        result = None
        if not _offline():
            if self.api_key and self.api_key != "your_openweather_api_key_here":
                result = self._try(self._fetch_openweathermap)
            if result is None:
                result = self._try(self._fetch_open_meteo)
        if result is None:
            result = self._unavailable()

        self._cache, self._cache_time = result, time.time()
        return result

    @staticmethod
    def _try(fn):
        try:
            return fn()
        except Exception as e:  # network errors, bad payloads
            print(f"[Weather] {fn.__name__} failed: {e}")
            return None

    def _fetch_open_meteo(self) -> Dict[str, Any]:
        resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": COLOMBO_COORDS["lat"],
                "longitude": COLOMBO_COORDS["lon"],
                "daily": "precipitation_sum,precipitation_probability_max,weather_code",
                "past_days": 1,
                "forecast_days": 4,
                "timezone": "Asia/Colombo",
            },
            timeout=HTTP_TIMEOUT,
        )
        resp.raise_for_status()
        d = resp.json()["daily"]
        days = [
            {
                "date": d["time"][i],
                "precipitation_mm": round(float(d["precipitation_sum"][i] or 0.0), 1),
                "rain_probability": d["precipitation_probability_max"][i],
                "condition": _WMO.get(d["weather_code"][i], "Unknown"),
            }
            for i in range(len(d["time"]))
        ]
        # First entry is yesterday (past_days=1)
        return {
            "source": "open_meteo",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "degraded": False,
            "observed_24h_mm": days[0]["precipitation_mm"],
            "daily": days[1:],
        }

    def _fetch_openweathermap(self) -> Dict[str, Any]:
        resp = requests.get(
            "https://api.openweathermap.org/data/2.5/forecast",
            params={**COLOMBO_COORDS, "appid": self.api_key, "units": "metric"},
            timeout=HTTP_TIMEOUT,
        )
        resp.raise_for_status()
        totals, probs, conds = defaultdict(float), defaultdict(float), {}
        for item in resp.json().get("list", []):
            local_date = datetime.fromtimestamp(item["dt"], COLOMBO_TZ).date().isoformat()
            totals[local_date] += item.get("rain", {}).get("3h", 0.0)
            probs[local_date] = max(probs[local_date], item.get("pop", 0.0) * 100)
            conds.setdefault(local_date, item.get("weather", [{}])[0].get("main", "Unknown"))
        days = [
            {"date": k, "precipitation_mm": round(totals[k], 1), "rain_probability": round(probs[k]), "condition": conds[k]}
            for k in sorted(totals)[:4]
        ]
        # OWM's free forecast has no history; use today's rain as the best proxy for the last 24h
        return {
            "source": "openweathermap",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "degraded": False,
            "observed_24h_mm": days[0]["precipitation_mm"] if days else 0.0,
            "daily": days,
        }

    @staticmethod
    def _unavailable() -> Dict[str, Any]:
        today = datetime.now(COLOMBO_TZ).date()
        return {
            "source": "unavailable",
            "fetched_at": datetime.now(timezone.utc).isoformat(),
            "degraded": True,
            "observed_24h_mm": 0.0,
            "daily": [
                {"date": (today + timedelta(days=i)).isoformat(), "precipitation_mm": 0.0, "rain_probability": None, "condition": "Unknown"}
                for i in range(4)
            ],
        }
