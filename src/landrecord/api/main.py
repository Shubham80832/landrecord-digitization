import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from landrecord import __version__
from landrecord.api.routes import audit, auth, dashboard, documents, exports, records, users
from landrecord.config import settings
from landrecord.core.bootstrap import ensure_admin
from landrecord.core.db import SessionLocal, init_db

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        ensure_admin(db)
    yield


app = FastAPI(
    title="Land Record Digitization API",
    version=__version__,
    lifespan=lifespan,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PREFIX = "/api/v1"
for router in (auth.router, users.router, documents.router, records.router,
               dashboard.router, exports.router, audit.router):
    app.include_router(router, prefix=PREFIX)


@app.get(f"{PREFIX}/health", tags=["system"])
def health() -> dict:
    return {"status": "ok", "version": __version__}
