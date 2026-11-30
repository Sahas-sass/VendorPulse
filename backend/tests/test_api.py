"""
VendorPulse - API tests (pytest + FastAPI TestClient). Run from the repo root:  pytest backend/tests
Network access is disabled (TESTING=1) and a throwaway SQLite database is used.
"""

import os
import tempfile

os.environ["TESTING"] = "1"
os.environ["VENDORPULSE_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
# Empty (not unset) so load_dotenv() cannot re-populate them from a developer's .env
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def _register(email="coord@example.org", name="Test Coordinator"):
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": "s3cure-pass", "organization": "Test NGO"})
    if r.status_code == 409:
        r = client.post("/api/auth/login", json={"email": email, "password": "s3cure-pass"})
    assert r.status_code in (200, 201), r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


AUTH = None


def auth():
    global AUTH
    AUTH = AUTH or _register()
    return AUTH


def test_register_login_me_logout():
    r = client.post("/api/auth/register", json={"name": "Nimal", "email": "Nimal@Example.org", "password": "longpassword"})
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "nimal@example.org" and body["token"]
    assert "password_hash" not in body["user"]

    assert client.post("/api/auth/register", json={"name": "Dup", "email": "nimal@example.org", "password": "longpassword"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": "nimal@example.org", "password": "wrong-password"}).status_code == 401

    token = client.post("/api/auth/login", json={"email": "NIMAL@example.org", "password": "longpassword"}).json()["token"]
    h = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/me", headers=h).json()["name"] == "Nimal"
    assert client.post("/api/auth/logout", headers=h).status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_register_validation():
    assert client.post("/api/auth/register", json={"name": "A", "email": "x@y.z", "password": "longpassword"}).status_code == 422
    assert client.post("/api/auth/register", json={"name": "Abc", "email": "not-an-email", "password": "longpassword"}).status_code == 422
    assert client.post("/api/auth/register", json={"name": "Abc", "email": "a@b.co", "password": "short"}).status_code == 422


def test_dispatch_endpoints_require_sign_in():
    assert client.get("/api/dispatches").status_code == 401
    assert client.post("/api/dispatch/authorize", json={"zone_id": "ZONE-PETTAH-01"}).status_code == 401
    assert client.get("/api/dispatches", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["database"].startswith("sqlite")


def test_zones():
    zones = client.get("/api/zones").json()
    assert len(zones) == 5
    assert next(z for z in zones if z["block_code"] == "P-04")["registered_vendors"] == 142


def test_live_mode_is_labelled_and_degraded_offline():
    body = client.get("/api/predictions").json()
    assert body["mode"] == "live"
    assert body["scenario"] is None
    assert body["degraded"] is True            # no network in tests -> weather unavailable
    assert body["sources"]["weather"] == "unavailable"
    # With no weather and no news, nothing should be flagged
    assert all(z["status"] == "MONITOR" for z in body["zones"])
    assert all(z["capital_required_lkr"] == 0 for z in body["zones"])


def test_scenarios_listed():
    ids = {s["id"] for s in client.get("/api/scenarios").json()}
    assert {"monsoon_flood_strike", "moderate_rain", "moderate_rain_strike", "normal_day"} <= ids


def test_flood_scenario_flags_pettah_with_explanations():
    body = client.get("/api/predictions", params={"scenario": "monsoon_flood_strike"}).json()
    assert body["mode"] == "scenario"
    pettah = next(z for z in body["zones"] if z["block_code"] == "P-04")
    assert pettah["status"] == "CRITICAL"
    assert len(pettah["horizons"]) == 3
    assert pettah["capital_required_lkr"] > 0
    factors = {d["factor"] for d in pettah["risk_drivers"]}
    assert "rain" in factors
    assert any("Pettah" in e["headline"] for e in pettah["evidence"])
    # Sorted: CRITICAL zones first
    order = {"CRITICAL": 0, "HIGH_RISK": 1, "MONITOR": 2}
    statuses = [order[z["status"]] for z in body["zones"]]
    assert statuses == sorted(statuses)


def test_compounding_rain_and_strike():
    """Core claim: moderate rain alone is safe, rain + transit strike collapses Pettah."""
    rain = client.get("/api/predictions/ZONE-PETTAH-01", params={"scenario": "moderate_rain"}).json()
    both = client.get("/api/predictions/ZONE-PETTAH-01", params={"scenario": "moderate_rain_strike"}).json()
    assert rain["status"] == "MONITOR"
    assert both["status"] in ("HIGH_RISK", "CRITICAL")
    assert both["collapse_probability"] - rain["collapse_probability"] > 30


def test_normal_day_is_quiet():
    body = client.get("/api/predictions", params={"scenario": "normal_day"}).json()
    assert all(z["status"] == "MONITOR" for z in body["zones"])


def test_unknown_scenario_and_zone():
    assert client.get("/api/predictions", params={"scenario": "nope"}).status_code == 404
    assert client.get("/api/predictions/ZONE-NOPE").status_code == 404


def test_dispatch_lifecycle():
    r = client.post("/api/dispatch/authorize", headers=auth(), json={
        "zone_id": "ZONE-PETTAH-01", "scenario": "monsoon_flood_strike",
    })
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["status"] == "AUTHORIZED" and d["mode"] == "scenario"
    assert d["coordinator_name"] == "Test Coordinator" and d["created_by"]
    assert d["vendors_count"] == 142 and d["capital_authorized_lkr"] > 0
    assert d["action_window_expires_at"]

    assert client.patch(f"/api/dispatches/{d['id']}", headers=auth(), json={"status": "COMPLETED"}).status_code == 409
    assert client.patch(f"/api/dispatches/{d['id']}", headers=auth(), json={"status": "DISPATCHED"}).json()["status"] == "DISPATCHED"
    assert client.patch(f"/api/dispatches/{d['id']}", headers=auth(), json={"status": "COMPLETED"}).json()["status"] == "COMPLETED"
    assert client.patch("/api/dispatches/DISP-NOPE", headers=auth(), json={"status": "CANCELLED"}).status_code == 404

    assert any(x["id"] == d["id"] for x in client.get("/api/dispatches", headers=auth()).json())


def test_dispatch_requires_capital_when_zone_not_at_risk():
    r = client.post("/api/dispatch/authorize", headers=auth(), json={"zone_id": "ZONE-PETTAH-01", "scenario": "normal_day"})
    assert r.status_code == 422
    r = client.post("/api/dispatch/authorize", headers=auth(), json={"zone_id": "ZONE-PETTAH-01", "scenario": "normal_day", "capital_authorized_lkr": 500000})
    assert r.status_code == 200


def test_evaluation():
    rows = client.get("/api/evaluation").json()
    assert len(rows) == 3
    vp = rows[0]
    assert vp["false_positive_rate"] < 0.20
    assert vp["f1_score"] > max(r["f1_score"] for r in rows[1:])


def test_refresh_requires_sign_in_and_is_rate_limited():
    assert client.post("/api/pipeline/refresh").status_code == 401
    first = client.post("/api/pipeline/refresh", params={"scenario": "normal_day"}, headers=auth())
    assert first.status_code == 200
    second = client.post("/api/pipeline/refresh", params={"scenario": "normal_day"}, headers=auth())
    assert second.status_code == 200
    assert second.json()["generated_at"] == first.json()["generated_at"]  # served from cache within cooldown


def test_dispatch_input_limits():
    base = {"zone_id": "ZONE-PETTAH-01", "scenario": "monsoon_flood_strike"}
    assert client.post("/api/dispatch/authorize", headers=auth(), json={**base, "capital_authorized_lkr": -5}).status_code == 422
    assert client.post("/api/dispatch/authorize", headers=auth(), json={**base, "capital_authorized_lkr": 9e12}).status_code == 422
    assert client.post("/api/dispatch/authorize", headers=auth(), json={**base, "vendors_count": 0}).status_code == 422
    assert client.post("/api/dispatch/authorize", headers=auth(), json={**base, "notes": "x" * 501}).status_code == 422


def test_cors_does_not_allow_credentials():
    r = client.options("/api/dispatches", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-credentials") != "true"
