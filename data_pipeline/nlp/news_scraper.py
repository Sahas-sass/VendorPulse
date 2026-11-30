"""
VendorPulse - Sri Lankan civic & transit news ingestion (RSS).

Fetches live RSS items from Sri Lankan news sites (in parallel) and runs them through the Colombo
entity extractor. Only items that mention a known Colombo commercial zone AND a disruption
category are returned. No synthetic reports are injected here; demo bulletins live in
data_pipeline/scenarios.py.
"""

import os
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Tuple

import requests

from .entity_extractor import ColomboCivicEntityExtractor

# NewsFirst was dropped: its feed returns 403 to all automated clients.
RSS_FEEDS = [
    {"source": "Ada Derana", "url": "https://www.adaderana.lk/rss.php"},
    {"source": "Newswire", "url": "https://www.newswire.lk/feed/"},
    {"source": "Daily Mirror", "url": "https://www.dailymirror.lk/rss/breaking_news/108"},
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

        with ThreadPoolExecutor(max_workers=len(RSS_FEEDS)) as pool:
            results = list(pool.map(self._fetch_feed, RSS_FEEDS))
        raw = []
        for feed, (items, status) in zip(RSS_FEEDS, results):
            raw.extend(items)
            self.last_status[feed["source"]] = status

        self._cache = self.analyse(raw)
        self._cache_time = time.time()
        return self._cache

    def _fetch_feed(self, feed: Dict[str, str]) -> Tuple[List[Dict[str, Any]], str]:
        try:
            resp = requests.get(feed["url"], timeout=6, headers={"User-Agent": self.user_agent})
            resp.raise_for_status()
            items = ET.fromstring(resp.content).findall(".//item")[:MAX_ITEMS_PER_FEED]
            return [{
                "source": feed["source"],
                "headline": (item.findtext("title") or "").strip(),
                "summary": (item.findtext("description") or "")[:300],
                "published_at": item.findtext("pubDate") or "",
                "url": item.findtext("link") or "",
            } for item in items], f"ok ({len(items)} items)"
        except Exception as e:
            return [], f"failed: {type(e).__name__}"
