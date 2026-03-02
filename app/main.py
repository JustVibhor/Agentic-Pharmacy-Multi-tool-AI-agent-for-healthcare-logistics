"""
Balaji Medicos – WhatsApp AI Ordering System
FastAPI Application Entry Point
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.database import create_all_tables
from app.routers import admin, webhook

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    logger.info("Starting Balaji Medicos API…")
    await create_all_tables()
    logger.info("Database tables ready.")
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title="Balaji Medicos – WhatsApp Ordering API",
    description=(
        "Deterministic WhatsApp ordering system for Balaji Medicos. "
        "AI is used only for prescription image extraction."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Restrict to your admin panel domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(webhook.router)
app.include_router(admin.router)

# ── Static admin panel ────────────────────────────────────────────────────────
app.mount("/admin_panel", StaticFiles(directory="admin_panel", html=True), name="admin_panel")


@app.get("/", tags=["Health"])
async def health_check() -> dict:
    return {"status": "ok", "service": "Balaji Medicos WhatsApp Ordering API"}
