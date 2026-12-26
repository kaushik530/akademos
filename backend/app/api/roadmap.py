from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.roadmap import RoadmapResponse
from app.services.roadmap_service import build_roadmap

router = APIRouter(prefix="/roadmap", tags=["Roadmap"])


@router.get("", response_model=RoadmapResponse)
def read_roadmap(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RoadmapResponse:
    """Return a deterministic roadmap built only from the authenticated learner's evidence."""
    return build_roadmap(db, current_user)
