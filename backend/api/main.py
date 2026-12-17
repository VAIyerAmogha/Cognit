"""The FastAPI application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, AsyncExitStack
from typing import Literal

from fastapi import FastAPI, Response, status
from pydantic import BaseModel

from db import client as db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Code before `yield` runs at startup, code after it at shutdown."""
    from core.config import configure_tracing
    configure_tracing()
    async with AsyncExitStack() as stack:
        import asyncio
        app.state.spike_stack = stack
        app.state.spike_lock = asyncio.Lock()
        app.state.spike_graph = None
        try:
            yield
        finally:
            await db.close_client()
            from langsmith.run_trees import get_cached_client
            get_cached_client().flush()


app = FastAPI(title="Cognit", lifespan=lifespan)


class Health(BaseModel):
    status: Literal["ok"] = "ok"


class HealthError(BaseModel):
    status: Literal["error"] = "error"
    detail: str


@app.get("/health")
def health() -> Health:
    return Health()


@app.get("/health/db", responses={503: {"model": HealthError}})
async def health_db(response: Response) -> Health | HealthError:
    """Ping MongoDB. 200 if it answers, 503 if it does not."""
    try:
        await db.ping()
    except Exception as exc:  # any failure means "database not usable"
        # Only the error type, never the message: it can contain the host or URI.
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthError(detail=type(exc).__name__)
    return Health()

from api.routes.spike import router
app.include_router(router)
