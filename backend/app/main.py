from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.assessments import router as assessments_router
from app.api.auth import router as auth_router
from app.api.curriculum import router as curriculum_router
from app.api.diagnosis import router as diagnosis_router
from app.api.onboarding import router as onboarding_router
from app.database import init_db

# Security (Day 3 follow-up): the pre-existing legacy router
# (``app.api.routes``) is intentionally NOT mounted. It authenticated requests
# only with a client-supplied ``X-Student-ID`` header and exposed unauthenticated
# reads/writes of learner records. Its source, models, services and tables are
# preserved for a future authenticated migration, but no route from it is served.


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Create registered tables, apply additive startup migrations, and seed
    # the canonical curriculum. The reviewed Day 9 Alembic revision is also
    # available for deployments; see docs/curriculum/DATABASE_AND_MIGRATIONS.md.
    init_db()
    yield


app = FastAPI(title="Akademos API", version="1.0.0", lifespan=lifespan)

origins = [
    value.strip()
    for value in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if value.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api")
app.include_router(assessments_router, prefix="/api")
app.include_router(onboarding_router, prefix="/api")
app.include_router(diagnosis_router, prefix="/api")
app.include_router(curriculum_router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok", "service": "akademos-api"}
