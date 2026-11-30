"""
VendorPulse - FastAPI Main Application Entrypoint
ModelX 2.0 | Team Nexio | IEEE CIS Student Chapter, IIT
"""

import os
import sys
from pathlib import Path

# Ensure root repository directory and backend directory are in sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Load environment configuration
load_dotenv()

try:
    from backend.app.api.endpoints import router as api_router
    from backend.app.api.auth import router as auth_router
except ImportError:
    from app.api.endpoints import router as api_router
    from app.api.auth import router as auth_router

app = FastAPI(
    title="VendorPulse Early-Warning Intelligence API",
    version="2.0.0",
    description="Predictive multi-modal early-warning platform for hyper-local informal vendor liquidity shielding.",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for local Vite development and production clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # auth uses bearer tokens, never cookies
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Core API routes
app.include_router(auth_router)
app.include_router(api_router)

@app.get("/")
def root():
    return {
        "platform": "VendorPulse (ModelX 2.0)",
        "team": "Nexio (IEEE CIS Student Chapter, IIT & University of Moratuwa)",
        "author": "Sahas Abeygunarathne",
        "status": "Online",
        "api_documentation": "/docs",
        "core_endpoints": [
            "/api/health",
            "/api/auth/register",
            "/api/auth/login",
            "/api/auth/me",
            "/api/zones",
            "/api/scenarios",
            "/api/predictions?scenario=<id>",
            "/api/predictions/{zone_id}",
            "/api/pipeline/refresh",
            "/api/dispatch/authorize",
            "/api/dispatches",
            "/api/dispatches/{id}",
            "/api/evaluation"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    uvicorn.run("backend.main:app", host=host, port=port, reload=True)
