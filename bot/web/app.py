"""FastAPI web dashboard — same data layer as the messenger bot."""

from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from bot.config import load_prepared_settings
from bot.container import ApplicationContainer

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"
_container: ApplicationContainer | None = None


def get_container() -> ApplicationContainer:
    if _container is None:
        raise RuntimeError("Application container is not initialized")
    return _container


def _expected_dashboard_token() -> str:
    return getattr(get_container().settings, "dashboard_token", "") or ""


def _check_dashboard_token(
    x_dashboard_token: str | None = Header(default=None),
    dashboard_token: str | None = Query(default=None),
) -> None:
    expected = _expected_dashboard_token()
    if not expected:
        return
    token = x_dashboard_token or dashboard_token
    if token != expected:
        raise HTTPException(status_code=401, detail="Invalid dashboard token")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _container
    if _container is None:
        _container = ApplicationContainer(load_prepared_settings(verify_bot=False))
    logger.info(
        "Web dashboard ready | server=%s | http://%s:%s",
        _container.settings.server,
        _container.settings.web_host,
        _container.settings.web_port,
    )
    yield
    await _container.close()
    _container = None


app = FastAPI(
    title="TrueConf Admin Dashboard",
    description="Web UI for InfraLink TrueConf Server monitoring",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/dashboard", dependencies=[Depends(_check_dashboard_token)])
async def dashboard_summary() -> dict[str, Any]:
    container = get_container()
    container.reload_state()
    return await container.dashboard.get_summary()


@app.get("/api/sync", dependencies=[Depends(_check_dashboard_token)])
async def sync_snapshot() -> dict[str, Any]:
    """Full snapshot: metrics, settings, all conference lists (same moment in time)."""
    return await get_container().build_sync_payload()


@app.get("/api/events", dependencies=[Depends(_check_dashboard_token)])
async def sync_events() -> StreamingResponse:
    """Server-Sent Events: push when state or TrueConf data changes."""

    async def event_generator():
        container = get_container()
        last_revision = -1
        generation = container.sync.generation
        while True:
            try:
                payload = await container.build_sync_payload()
                revision = payload.get("state_revision", 0)
                if revision != last_revision or container.sync.generation != generation:
                    last_revision = revision
                    generation = container.sync.generation
                data = json.dumps(payload, ensure_ascii=False)
                yield f"data: {data}\n\n"
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("SSE sync failed")
                yield 'data: {"error": "sync_failed"}\n\n'

            changed = await container.sync.wait_for_change(
                generation,
                timeout=container.SYNC_PUSH_INTERVAL_SEC,
            )
            if changed:
                generation = container.sync.generation

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/conferences/running", dependencies=[Depends(_check_dashboard_token)])
async def conferences_running() -> dict[str, Any]:
    get_container().reload_state()
    items = await get_container().dashboard.get_running_conferences()
    return {"items": items, "count": len(items)}


@app.get("/api/conferences/upcoming", dependencies=[Depends(_check_dashboard_token)])
async def conferences_upcoming(hours: int = 24) -> dict[str, Any]:
    get_container().reload_state()
    items = await get_container().dashboard.get_upcoming_conferences(hours=hours)
    return {"items": items, "count": len(items), "hours": hours}


@app.get("/api/conferences/scheduled", dependencies=[Depends(_check_dashboard_token)])
async def conferences_scheduled() -> dict[str, Any]:
    get_container().reload_state()
    items = await get_container().dashboard.get_scheduled_conferences()
    return {"items": items, "count": len(items)}


@app.patch("/api/settings/reports", dependencies=[Depends(_check_dashboard_token)])
async def toggle_reports(body: dict[str, Any]) -> dict[str, Any]:
    enabled = bool(body.get("enabled"))
    container = get_container()
    container.reload_state()
    container.dashboard.set_hourly_reports(enabled)
    container.persist_state()
    return {
        "hourly_reports_enabled": container.state.hourly_reports_enabled,
        "state_revision": container.state.state_revision,
    }


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
