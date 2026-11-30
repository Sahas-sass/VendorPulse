"""
VendorPulse - Sri Lankan civic & transit news ingestion (RSS).

Fetches live RSS items from Ada Derana and NewsFirst and runs them through the Colombo
entity extractor. Only items that mention a known Colombo commercial zone AND a disruption
category are returned. No synthetic reports are injected here; demo bulletins live in
data_pipeline/scenarios.py.
"""

import os
import time
import xml.etree.ElementTree as ET
from typing import Any, Dict, List

import requests

from .entity_extractor import ColomboCivicEntityExtractor

RSS_FEEDS = [
    {"source": "Ada Derana", "url": "https://www.adaderana.lk/rss.php"},
    {"source": "NewsFirst", "url": "https://www.newsfirst.lk/feed/"},
]
CACHE_TTL_SECONDS = 15 * 60
MAX_ITEMS_PER_FEED = 30


class ColomboNewsScraper:
    def __init__(self):
        self.extractor = ColomboCivicEntityExtractor()
        self.user_agent = os.getenv("SCRAPER_USER_AGENT", "VendorPulse-Research-Bot/1.0")
        self._cache: List[Dict[str, Any]] = []
        self._cache_time = 0.0
        self.last_status: Dict[str, str] = {}

    def analyse(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Runs NLP over raw {source, headline, summary, published_at} items; keeps zone-relevant disruptions."""
        out = []
        for it in items:
            nlp = self.extractor.extract_from_text(it["headline"], it.get("summary", ""))
            if nlp["matched_zones"] and nlp["detected_categories"]:
                out.append({**it, "nlp_data": nlp})
        return out

    def fetch_recent_civic_disruptions(self) -> List[Dict[str, Any]]:
        if os.getenv("TESTING", "").lower() in ("1", "true", "yes") or os.getenv("VENDORPULSE_OFFLINE", "").lower() in ("1", "true", "yes"):
            self.last_status = {f["source"]: "skipped (offline)" for f in RSS_FEEDS}
            return []
        if time.time() - self._cache_time < CACHE_TTL_SECONDS:
            return self._cache

        raw = []
        for feed in RSS_FEEDS:
            try:
                resp = requests.get(feed["url"], timeout=5, headers={"User-Agent": self.user_agent})
                resp.raise_for_status()
                items = ET.fromstring(resp.content).findall(".//item")[:MAX_ITEMS_PER_FEED]
                for item in items:
                    raw.append({
                        "source": feed["source"],
                        "headline": (item.findtext("title") or "").strip(),
                        "summary": (item.findtext("description") or "")[:300],
                        "published_at": item.findtext("pubDate") or "",
                        "url": item.findtext("link") or "",
                    })
                self.last_status[feed["source"]] = f"ok ({len(items)} items)"
            except Exception as e:
                self.last_status[feed["source"]] = f"failed: {type(e).__name__}"

        self._cache = self.analyse(raw)
        self._cache_time = time.time()
        return self._cache
