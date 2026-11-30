"""
VendorPulse - Colombo Civic & Transit Entity Extraction Pipeline (NLP / NER)
Extracts hyper-local geographic entities, disruption categories, and severity ratings
from unstructured Sri Lankan news bulletins and municipal announcements (e.g., Ada Derana, NewsFirst).
"""

import re
from typing import Dict, Any, List, Optional

# Colombo Geographic Gazetteers mapped to standard zones & coordinates
COLOMBO_LOCATION_GAZETTEER = {
    "ZONE-PETTAH-01": [
        "pettah", "pettah market", "bodhiraja mawatha", "bodhiraja", "5th cross", "second cross",
        "2nd cross", "main street colombo 11", "pettah bus stand", "central bus stand", "gas works junction"
    ],
    "ZONE-FORT-01": [
        "fort", "colombo fort", "fort railway station", "olcott mawatha", "front street", "lotus road",
        "york street", "ceylon shipping", "bank of ceylon mawatha"
    ],
    "ZONE-MALIGAWATTA-01": [
        "maligawatta", "maligawatte", "jayantha weerasekara mawatha", "vegetable market maligawatta",
        "pradeepa mawatha", "khettarama"
    ],
    "ZONE-MARADANA-01": [
        "maradana", "technical junction", "sri sangaraja mawatha", "maradana railway", "deans road",
        "elphinstone theatre junction"
    ],
    "ZONE-KOLLUPITIYA-01": [
        "kollupitiya", "colpetty", "galle road colombo 3", "station road kollupitiya", "turret road"
    ]
}

# Categorical disruption patterns with severity weighting
DISRUPTION_PATTERNS = {
    "FLOODING": {
        "keywords": ["flooded", "flooding", "waterlogged", "waterlogging", "submerged", "inundated", 
                     "drainage overflow", "drainage blockage", "heavy rain", "torrential", "canal overflow"],
        "base_severity": 0.85
    },
    "TRANSIT_STRIKE": {
        "keywords": ["bus strike", "route suspended", "strike action", "train delay", "railway strike", 
                     "route 138 suspended", "private bus strike", "go slow", "transit paralysis", "halted operations"],
        "base_severity": 0.90
    },
    "ROAD_CLOSURE": {
        "keywords": ["road closed", "diversion", "traffic diverted", "blocked for vehicular traffic", 
                     "impassable", "temporary closure", "barricaded"],
        "base_severity": 0.70
    },
    "CIVIC_UNREST": {
        "keywords": ["protest", "demonstration", "tear gas", "water cannon", "march", "gathering"],
        "base_severity": 0.75
    },
    "SUPPLY_CHAIN": {
        "keywords": ["wholesale delivery halted", "produce shortage", "market closure", "perishables blocked"],
        "base_severity": 0.65
    }
}

ROUTE_PATTERN = re.compile(r"\broute\s*(?:no\.?\s*)?(\d{1,3})\b")

CATEGORY_LABELS = {
    "FLOODING": "Street flooding reported",
    "TRANSIT_STRIKE": "Transit stoppage reported",
    "ROAD_CLOSURE": "Road closure / diversion",
    "CIVIC_UNREST": "Protest and police diversions",
    "SUPPLY_CHAIN": "Wholesale supply disruption",
    "GENERAL_MUNICIPAL_ALERT": "Municipal advisory issued",
}


class ColomboCivicEntityExtractor:
    """
    Rule-based (gazetteer + keyword) extractor for Colombo civic disruption news.
    Maps a headline/summary to commercial zones, disruption categories, affected bus routes
    and a severity score. Items that mention no known Colombo zone are NOT assigned to any zone.
    """

    def __init__(self):
        self.gazetteer = COLOMBO_LOCATION_GAZETTEER
        self.patterns = DISRUPTION_PATTERNS

    def extract_from_text(self, headline: str, summary: str = "") -> Dict[str, Any]:
        text = f"{headline} {summary}".lower()

        matched_zones: List[str] = []
        matched_landmarks: List[str] = []
        for zone_id, synonyms in self.gazetteer.items():
            for synonym in synonyms:
                if re.search(r"\b" + re.escape(synonym) + r"\b", text):
                    if zone_id not in matched_zones:
                        matched_zones.append(zone_id)
                    matched_landmarks.append(synonym.title())

        categories: List[str] = []
        severity = 0.0
        for category, info in self.patterns.items():
            if any(kw in text for kw in info["keywords"]):
                categories.append(category)
                severity = max(severity, info["base_severity"])

        if not categories and any(w in text for w in ["warning", "alert", "halt"]):
            categories.append("GENERAL_MUNICIPAL_ALERT")
            severity = 0.50

        routes = sorted(set(ROUTE_PATTERN.findall(text)), key=int)
        transit_suspensions: List[str] = []
        if "TRANSIT_STRIKE" in categories:
            transit_suspensions = [f"Bus Route {r} suspended" for r in routes] or ["Transit stoppage reported"]

        road_closures: List[str] = []
        if "ROAD_CLOSURE" in categories or "FLOODING" in categories:
            road = next((lm for lm in matched_landmarks if "mawatha" in lm.lower() or "road" in lm.lower() or "street" in lm.lower()), None)
            if "ROAD_CLOSURE" in categories:
                road_closures.append(f"{road} closed / diverted" if road else "Road closure reported")
            if "FLOODING" in categories:
                road_closures.append(f"Flooding at {road}" if road else "Street flooding reported")

        return {
            "matched_zones": matched_zones,
            "matched_landmarks": sorted(set(matched_landmarks)),
            "detected_categories": categories,
            "risk_drivers": [CATEGORY_LABELS[c] for c in categories][:3],
            "transit_suspensions": transit_suspensions,
            "road_closures": road_closures,
            "severity_score": round(severity, 2),
            "confidence": 0.90 if matched_zones and categories else 0.65,
        }
