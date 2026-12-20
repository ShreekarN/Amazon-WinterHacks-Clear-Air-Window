from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import forecasts, health, history, locations, observations, recommendations, recovery, reliability
from app.config import get_settings
from app.errors import register_error_handlers

settings = get_settings()
logging.basicConfig(level=settings.log_level)

app = FastAPI(title=settings.app_name, version="1.0.0")
register_error_handlers(app)

# Local FastAPI CORS. On Lambda, Function URL CORS is the single source of CORS headers.
if not settings.is_lambda:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins or ["http://localhost:5173"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

app.include_router(health.router)
app.include_router(locations.router)
app.include_router(observations.router)
app.include_router(forecasts.router)
app.include_router(history.router)
app.include_router(recovery.router)
app.include_router(reliability.router)
app.include_router(recommendations.router)
