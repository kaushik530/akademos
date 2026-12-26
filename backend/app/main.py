from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.assessments import router as assessments_router
from app.api.auth import router as auth_router
from app.api.diagnosis import router as diagnosis_router
from app.api.knowledge_graph import router as knowledge_graph_router
from app.api.lessons import router as lessons_router
from app.api.onboarding import router as onboarding_router
from app.api.overview import router as overview_router
from app.api.roadmap import router as roadmap_router
from app.database import init_db

# Security (Day 3 follow-up): the pre-existing legacy router
# (``app.api.routes``) is intentionally NOT mounted. It authenticated requests
# only with a client-supplied ``X-Student-ID`` header and exposed unauthenticated
# reads/writes of learner records. Its source, models, services and tables are
# preserved for a future authenticated migration, but no route from it is served.


@asynccontextmanager
async def lifespan(_: FastAPI):
    # MVP schema creation through the existing SQLAlchemy metadata. See the
    # Day 2 ADR for why this milestone does not add new Alembic revisions.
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
app.include_router(knowledge_graph_router, prefix="/api")
app.include_router(lessons_router, prefix="/api")
app.include_router(overview_router, prefix="/api")
app.include_router(roadmap_router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok", "service": "akademos-api"}
