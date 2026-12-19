from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.schemas.curriculum import (
    CurriculumGraphResponse,
    CurriculumOverviewResponse,
    CurriculumProgressResponse,
    CurriculumScope,
    ConceptDetailResponse,
    ModuleDetailResponse,
    ModuleListResponse,
)
from app.services.curriculum_service import (
    CurriculumNotFoundError,
    get_concept,
    get_graph,
    get_module,
    get_overview,
    get_progress,
    list_modules,
)

router = APIRouter(prefix="/curriculum", tags=["Curriculum"])

_SCOPE_QUERY = Query(
    default=None,
    description=(
        "Optional curriculum scope filter. Fundamentals covers the "
        "beginner-intermediate targets across all 13 modules; Interview Ready "
        "covers all knowledge components at intermediate-advanced targets."
    ),
)


def _not_found(exc: CurriculumNotFoundError) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.get(
    "",
    response_model=CurriculumOverviewResponse,
    summary="Get the canonical DSA curriculum overview",
    description=(
        "Returns curriculum metadata, the proficiency framework, scope "
        "definitions and module summaries. Catalog data is shared by all "
        "learners and does not depend on learner progress."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Missing, invalid, or expired bearer token."
        }
    },
)
def read_curriculum(
    scope: CurriculumScope | None = _SCOPE_QUERY,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CurriculumOverviewResponse:
    return CurriculumOverviewResponse(**get_overview(db, scope=scope))


@router.get(
    "/modules",
    response_model=ModuleListResponse,
    summary="List curriculum modules",
    description=(
        "Lists all 13 curriculum modules with summary counts, optionally "
        "filtered to the knowledge components available in a scope."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Missing, invalid, or expired bearer token."
        }
    },
)
def read_modules(
    scope: CurriculumScope | None = _SCOPE_QUERY,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModuleListResponse:
    return ModuleListResponse(**list_modules(db, scope=scope))


@router.get(
    "/modules/{module_id}",
    response_model=ModuleDetailResponse,
    summary="Get one curriculum module with its hierarchy",
    description=(
        "Returns the module -> topic -> subtopic -> knowledge component "
        "hierarchy with descriptions, objectives, target depths and "
        "prerequisite edges."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Missing, invalid, or expired bearer token."
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "Unknown module identifier, or module has no concepts in the requested scope."
        },
    },
)
def read_module(
    module_id: str,
    scope: CurriculumScope | None = _SCOPE_QUERY,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModuleDetailResponse:
    try:
        return ModuleDetailResponse(**get_module(db, module_id, scope=scope))
    except CurriculumNotFoundError as exc:
        raise _not_found(exc)


@router.get(
    "/concepts/{concept_key}",
    response_model=ConceptDetailResponse,
    summary="Get one knowledge component",
    description=(
        "Returns a knowledge component's description, objectives, target "
        "depths in both scopes, incoming prerequisites and outgoing "
        "dependents."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Missing, invalid, or expired bearer token."
        },
        status.HTTP_404_NOT_FOUND: {
            "description": "Unknown concept key, or concept is outside the requested scope."
        },
    },
)
def read_concept(
    concept_key: str,
    scope: CurriculumScope | None = _SCOPE_QUERY,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConceptDetailResponse:
    try:
        return ConceptDetailResponse(**get_concept(db, concept_key, scope=scope))
    except CurriculumNotFoundError as exc:
        raise _not_found(exc)


@router.get(
    "/graph",
    response_model=CurriculumGraphResponse,
    summary="Get the curriculum prerequisite graph",
    description=(
        "Returns the prerequisite DAG as nodes and typed hard/soft edges with "
        "rationales. Optional scope filtering keeps only nodes in scope and "
        "edges whose endpoints are both in scope."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Missing, invalid, or expired bearer token."
        }
    },
)
def read_graph(
    scope: CurriculumScope | None = _SCOPE_QUERY,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CurriculumGraphResponse:
    return CurriculumGraphResponse(**get_graph(db, scope=scope))


@router.get(
    "/progress",
    response_model=CurriculumProgressResponse,
    summary="Get curriculum progress for the authenticated learner",
    description=(
        "Combines the canonical curriculum hierarchy for the learner's scope "
        "with existing BKT mastery labels and prerequisite eligibility. The "
        "scope defaults to the learner's saved onboarding track "
        "(`learner_preferences.desired_depth`) or Interview Ready when unset. "
        "Read-only: no mastery is written and no raw BKT probabilities are "
        "returned."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Missing, invalid, or expired bearer token."
        }
    },
)
def read_progress(
    scope: CurriculumScope | None = _SCOPE_QUERY,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CurriculumProgressResponse:
    return CurriculumProgressResponse(
        **get_progress(db, current_user, scope=scope)
    )
