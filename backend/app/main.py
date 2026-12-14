from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.assessments import router as assessments_router
from app.api.auth import router as auth_router
from app.api.routes import router
from app.database import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    # MVP schema creation through the existing SQLAlchemy metadata. See the
    # Day 2 ADR for why this milestone does not add new Alembic revisions.
    init_db()
    yield


app = FastAPI(title="Akademos API", version="1.0.0", lifespan=lifespan)

origins = [
    value.strip()
    for value in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
    if value.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(assessments_router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok", "service": "akademos-api"}
