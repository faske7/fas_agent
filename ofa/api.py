import asyncio
import os
import secrets
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI, Header, HTTPException
from pydantic import Field

from .engine import Engine
from .telegram import poll
from .tools import Strict


class Query(Strict):
    text: str = Field(min_length=1, max_length=500)


@asynccontextmanager
async def lifespan(app):
    key = os.getenv("OFA_API_KEY", "")
    if len(key) < 32 or not key.isascii():
        raise RuntimeError("Set OFA_API_KEY to a random ASCII secret of 32+ characters")
    app.state.key = key
    app.state.engine = Engine(router=getattr(app.state, "router", None))
    app.state.ready = asyncio.Event()
    task = None
    if os.getenv("TG_BOT_TOKEN"):
        if not os.getenv("TG_USERNAME") or int(os.getenv("TG_OWNER_ID", "0")) <= 0:
            raise RuntimeError("Set TG_OWNER_ID and TG_USERNAME")
        task = asyncio.create_task(poll(app.state.engine, app.state.ready))
    try:
        yield
    finally:
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/health")
async def health():
    return {"ok": True, "semantic_configured": bool(app.state.engine.router.score), "telegram_ready": app.state.ready.is_set(),
            "provider_configured": bool(os.getenv("BITNET_URL"))}


@app.post("/ask")
async def ask(body: Query, authorization: str = Header("")):
    if not secrets.compare_digest(authorization.encode(), ("Bearer " + app.state.key).encode()):
        raise HTTPException(401)
    return await app.state.engine.run("api:owner", body.text)
