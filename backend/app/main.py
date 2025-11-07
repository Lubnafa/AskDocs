"""FastAPI application entrypoint for AskDocs."""

from __future__ import annotations

from fastapi import FastAPI

from askdocs.interfaces.api import router as api_router
from askdocs.utils.logging import configure_logging


configure_logging()

app = FastAPI(title="AskDocs API", version="0.1.0")


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api_router, prefix="/api", tags=["askdocs"])


