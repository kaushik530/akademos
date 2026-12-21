from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.api.auth import get_current_user
from app.content.graph import load_graph
from app.models.user import User
from app.schemas.knowledge_graph import KnowledgeGraphResponse

router = APIRouter(prefix="/knowledge-graph", tags=["Knowledge Graph"])


@router.get(
    "",
    response_model=KnowledgeGraphResponse,
    summary="Return the canonical prerequisite graph",
    description=(
        "Return the canonical 10-KC / 9-edge prerequisite graph from "
        "backend/content/graph.json to an authenticated learner. Edge direction "
        "is prerequisite -> dependent; edge type is hard or soft. Read-only."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Missing, invalid, or expired bearer token."
        },
    },
)
def get_knowledge_graph(
    current_user: User = Depends(get_current_user),
) -> KnowledgeGraphResponse:
    """Serve the validated canonical graph; learner identity does not alter it."""
    graph = load_graph()
    return KnowledgeGraphResponse.model_validate(graph.model_dump())
