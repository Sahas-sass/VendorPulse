"""
VendorPulse - Persistence layer: coordinator accounts & sessions, bridge dispatches, prediction log.

Backend selection:
  * VENDORPULSE_DB_BACKEND=sqlite forces SQLite even if Supabase credentials exist
  * Supabase (managed PostgreSQL) when SUPABASE_URL and SUPABASE_KEY are set
  * otherwise a local SQLite file (VENDORPULSE_DB_PATH, default backend/vendorpulse.db,
    or /tmp/vendorpulse.db on Vercel where only /tmp is writable - NOT durable there).
"""

import hashlib
import hmac
import json
import logging
import os
import secrets
import sqlite3
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("VendorPulse.Database")

DISPATCH_FIELDS = [
    "id", "zone_id", "block_code", "coordinator_name", "vendors_count", "capital_authorized_lkr",
    "status", "mode", "action_window_expires_at", "created_at", "updated_at", "notes", "created_by",
]
USER_PUBLIC_FIELDS = ["id", "email", "name", "organization", "created_at"]
SESSION_DAYS = 30
PBKDF2_ITERATIONS = 200_000

ALLOWED_TRANSITIONS = {
    "AUTHORIZED": {"DISPATCHED", "CANCELLED"},
    "DISPATCHED": {"COMPLETED", "CANCELLED"},
    "COMPLETED": set(),
    "CANCELLED": set(),
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _default_sqlite_path() -> str:
    if os.getenv("VENDORPULSE_DB_PATH"):
        return os.environ["VENDORPULSE_DB_PATH"]
    if os.getenv("VERCEL"):
        return "/tmp/vendorpulse.db"
    return str(Path(__file__).resolve().parents[2] / "vendorpulse.db")


class InvalidTransition(Exception):
    pass


class EmailTaken(Exception):
    pass


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt_hex, digest_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations))
        return hmac.compare_digest(digest.hex(), digest_hex)
    except Exception:
        return False


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class DatabaseClient:
    def __init__(self, sqlite_path: Optional[str] = None):
        self.supabase = None
        url, key = os.getenv("SUPABASE_URL", ""), os.getenv("SUPABASE_KEY", "")
        force_sqlite = os.getenv("VENDORPULSE_DB_BACKEND", "").lower() == "sqlite"
        if url and key and sqlite_path is None and not force_sqlite:
            try:
                from supabase import create_client
                self.supabase = create_client(url, key)
                logger.info("Using Supabase backend")
            except Exception as e:
                logger.warning(f"Supabase unavailable ({e}); falling back to SQLite")

        self.sqlite_path = sqlite_path or _default_sqlite_path()
        self._lock = threading.Lock()
        if not self.supabase:
            self._init_sqlite()

    @property
    def backend_name(self) -> str:
        return "supabase" if self.supabase else f"sqlite ({self.sqlite_path})"

    # ---------- SQLite ----------
    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.sqlite_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_sqlite(self):
        with self._lock, self._conn() as c:
            c.execute("""
                CREATE TABLE IF NOT EXISTS bridge_dispatches (
                    id TEXT PRIMARY KEY, zone_id TEXT NOT NULL, block_code TEXT, coordinator_name TEXT NOT NULL,
                    vendors_count INTEGER NOT NULL, capital_authorized_lkr REAL NOT NULL, status TEXT NOT NULL,
                    mode TEXT NOT NULL DEFAULT 'live', action_window_expires_at TEXT, created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL, notes TEXT, created_by TEXT)""")
            cols = {r[1] for r in c.execute("PRAGMA table_info(bridge_dispatches)")}
            if "created_by" not in cols:
                c.execute("ALTER TABLE bridge_dispatches ADD COLUMN created_by TEXT")
            c.execute("""
                CREATE TABLE IF NOT EXISTS app_users (
                    id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE, name TEXT NOT NULL, organization TEXT,
                    password_hash TEXT NOT NULL, created_at TEXT NOT NULL)""")
            c.execute("""
                CREATE TABLE IF NOT EXISTS app_sessions (
                    token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL, created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL)""")
            c.execute("""
                CREATE TABLE IF NOT EXISTS risk_predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, zone_id TEXT NOT NULL, mode TEXT NOT NULL,
                    status TEXT NOT NULL, collapse_probability REAL NOT NULL, p50_risk REAL, p90_risk REAL,
                    forecast_window_hours INTEGER, risk_drivers TEXT, evaluated_at TEXT NOT NULL)""")

    # ---------- Users & sessions ----------
    def create_user(self, email: str, name: str, organization: Optional[str], password: str) -> Dict[str, Any]:
        email = email.strip().lower()
        if self.get_user_by_email(email):
            raise EmailTaken(email)
        user = {
            "id": uuid.uuid4().hex, "email": email, "name": name.strip(), "organization": (organization or "").strip() or None,
            "password_hash": hash_password(password), "created_at": _now(),
        }
        if self.supabase:
            self.supabase.table("app_users").insert(user).execute()
        else:
            try:
                with self._lock, self._conn() as c:
                    c.execute("INSERT INTO app_users (id, email, name, organization, password_hash, created_at) "
                              "VALUES (:id, :email, :name, :organization, :password_hash, :created_at)", user)
            except sqlite3.IntegrityError:
                raise EmailTaken(email)
        return {k: user[k] for k in USER_PUBLIC_FIELDS}

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        email = email.strip().lower()
        if self.supabase:
            res = self.supabase.table("app_users").select("*").eq("email", email).execute().data
            return res[0] if res else None
        with self._conn() as c:
            row = c.execute("SELECT * FROM app_users WHERE email = ?", (email,)).fetchone()
            return dict(row) if row else None

    def authenticate(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        user = self.get_user_by_email(email)
        if not user or not verify_password(password, user["password_hash"]):
            return None
        return {k: user[k] for k in USER_PUBLIC_FIELDS}

    def create_session(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        row = {"token_hash": _token_hash(token), "user_id": user_id, "created_at": now.isoformat(),
               "expires_at": (now + timedelta(days=SESSION_DAYS)).isoformat()}
        now_iso = now.isoformat()
        if self.supabase:
            self.supabase.table("app_sessions").delete().lt("expires_at", now_iso).execute()
            self.supabase.table("app_sessions").insert(row).execute()
        else:
            with self._lock, self._conn() as c:
                c.execute("DELETE FROM app_sessions WHERE expires_at < ?", (now_iso,))
                c.execute("INSERT INTO app_sessions (token_hash, user_id, created_at, expires_at) "
                          "VALUES (:token_hash, :user_id, :created_at, :expires_at)", row)
        return token

    def user_for_token(self, token: str) -> Optional[Dict[str, Any]]:
        th = _token_hash(token)
        if self.supabase:
            res = self.supabase.table("app_sessions").select("*").eq("token_hash", th).execute().data
            session = res[0] if res else None
        else:
            with self._conn() as c:
                row = c.execute("SELECT * FROM app_sessions WHERE token_hash = ?", (th,)).fetchone()
                session = dict(row) if row else None
        if not session or datetime.fromisoformat(session["expires_at"]) < datetime.now(timezone.utc):
            return None
        if self.supabase:
            res = self.supabase.table("app_users").select(",".join(USER_PUBLIC_FIELDS)).eq("id", session["user_id"]).execute().data
            return res[0] if res else None
        with self._conn() as c:
            row = c.execute(f"SELECT {', '.join(USER_PUBLIC_FIELDS)} FROM app_users WHERE id = ?", (session["user_id"],)).fetchone()
            return dict(row) if row else None

    def delete_session(self, token: str):
        th = _token_hash(token)
        if self.supabase:
            self.supabase.table("app_sessions").delete().eq("token_hash", th).execute()
        else:
            with self._lock, self._conn() as c:
                c.execute("DELETE FROM app_sessions WHERE token_hash = ?", (th,))

    # ---------- Predictions ----------
    def log_predictions(self, predictions: List[Dict[str, Any]], mode: str):
        rows = [{
            "zone_id": p["zone_id"], "mode": mode, "status": p["status"],
            "collapse_probability": p["collapse_probability"], "p50_risk": p["p50_risk"], "p90_risk": p["p90_risk"],
            "forecast_window_hours": p["forecast_window_hours"], "risk_drivers": p["risk_drivers"], "evaluated_at": _now(),
        } for p in predictions]
        try:
            if self.supabase:
                self.supabase.table("risk_predictions").insert(rows).execute()
            else:
                with self._lock, self._conn() as c:
                    c.executemany(
                        "INSERT INTO risk_predictions (zone_id, mode, status, collapse_probability, p50_risk, p90_risk, "
                        "forecast_window_hours, risk_drivers, evaluated_at) VALUES (:zone_id, :mode, :status, "
                        ":collapse_probability, :p50_risk, :p90_risk, :forecast_window_hours, :risk_drivers, :evaluated_at)",
                        [{**r, "risk_drivers": json.dumps(r["risk_drivers"])} for r in rows],
                    )
        except Exception as e:
            logger.warning(f"Prediction log failed: {e}")

    # ---------- Dispatches ----------
    def create_dispatch(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now()
        record = {
            "id": f"DISP-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
            "status": "AUTHORIZED", "created_at": now, "updated_at": now, **data,
        }
        record = {k: record.get(k) for k in DISPATCH_FIELDS}
        if self.supabase:
            self.supabase.table("bridge_dispatches").insert(record).execute()
        else:
            with self._lock, self._conn() as c:
                c.execute(f"INSERT INTO bridge_dispatches ({', '.join(DISPATCH_FIELDS)}) VALUES "
                          f"({', '.join(':' + f for f in DISPATCH_FIELDS)})", record)
        return record

    def list_dispatches(self) -> List[Dict[str, Any]]:
        if self.supabase:
            return self.supabase.table("bridge_dispatches").select("*").order("created_at", desc=True).execute().data
        with self._conn() as c:
            return [dict(r) for r in c.execute("SELECT * FROM bridge_dispatches ORDER BY created_at DESC")]

    def get_dispatch(self, dispatch_id: str) -> Optional[Dict[str, Any]]:
        if self.supabase:
            res = self.supabase.table("bridge_dispatches").select("*").eq("id", dispatch_id).execute().data
            return res[0] if res else None
        with self._conn() as c:
            row = c.execute("SELECT * FROM bridge_dispatches WHERE id = ?", (dispatch_id,)).fetchone()
            return dict(row) if row else None

    def update_dispatch_status(self, dispatch_id: str, new_status: str) -> Optional[Dict[str, Any]]:
        current = self.get_dispatch(dispatch_id)
        if current is None:
            return None
        if new_status not in ALLOWED_TRANSITIONS.get(current["status"], set()):
            raise InvalidTransition(f"Cannot move dispatch from {current['status']} to {new_status}")
        update = {"status": new_status, "updated_at": _now()}
        if self.supabase:
            self.supabase.table("bridge_dispatches").update(update).eq("id", dispatch_id).execute()
        else:
            with self._lock, self._conn() as c:
                c.execute("UPDATE bridge_dispatches SET status = ?, updated_at = ? WHERE id = ?",
                          (new_status, update["updated_at"], dispatch_id))
        return {**current, **update}


db_client = DatabaseClient()
