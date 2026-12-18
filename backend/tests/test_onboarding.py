from __future__ import annotations

from datetime import date, timedelta

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import create_db_engine
from app.migrations import apply_startup_migrations
from app.models.bkt import BKTState, BKTTrace
from app.models.learner_preferences import LearnerPreferences
from app.models.response import Response


def future_date(days: int = 30) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def valid_payload(**overrides) -> dict:
    payload = {
        "desired_depth": "interview_ready",
        "daily_study_minutes": 90,
        "available_days": [
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
        ],
        "target_date": future_date(),
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


def test_unauthenticated_get_returns_401(client):
    response = client.get("/api/onboarding")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_unauthenticated_put_returns_401(client):
    response = client.put("/api/onboarding", json=valid_payload())
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


# ---------------------------------------------------------------------------
# Create, retrieve and update
# ---------------------------------------------------------------------------


def test_get_returns_not_completed_when_no_preferences_exist(client, user_factory):
    _, headers = user_factory()

    response = client.get("/api/onboarding", headers=headers)

    assert response.status_code == 200, response.text
    assert response.json() == {"completed": False, "preferences": None}


def test_authenticated_learner_can_save_and_retrieve_preferences(
    client, user_factory
):
    user, headers = user_factory()
    target = future_date(30)

    saved = client.put(
        "/api/onboarding", headers=headers, json=valid_payload(target_date=target)
    )
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["completed"] is True
    preferences = body["preferences"]
    assert preferences["subject"] == "dsa"
    assert preferences["desired_depth"] == "interview_ready"
    assert preferences["daily_study_minutes"] == 90
    assert preferences["available_days"] == [
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
    ]
    assert preferences["target_date"] == target
    for removed in (
        "primary_goal",
        "additional_goals",
        "current_proficiency",
        "user_id",
    ):
        assert removed not in preferences

    fetched = client.get("/api/onboarding", headers=headers)
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["completed"] is True
    assert fetched.json()["preferences"] == preferences
    assert user["id"]  # the record belongs to the JWT learner


def test_learner_can_update_existing_preferences(client, user_factory, db_session):
    user, headers = user_factory()

    first = client.put("/api/onboarding", headers=headers, json=valid_payload())
    assert first.status_code == 200, first.text
    first_id = first.json()["preferences"]["id"]

    second = client.put(
        "/api/onboarding",
        headers=headers,
        json=valid_payload(
            desired_depth="fundamentals",
            daily_study_minutes=45,
            available_days=["saturday", "sunday"],
            target_date=None,
        ),
    )
    assert second.status_code == 200, second.text
    preferences = second.json()["preferences"]
    assert preferences["id"] == first_id
    assert preferences["desired_depth"] == "fundamentals"
    assert preferences["daily_study_minutes"] == 45
    assert preferences["available_days"] == ["saturday", "sunday"]
    assert preferences["target_date"] is None

    fetched = client.get("/api/onboarding", headers=headers)
    assert fetched.json()["preferences"] == preferences

    rows = (
        db_session.query(LearnerPreferences)
        .filter(LearnerPreferences.user_id == user["id"])
        .all()
    )
    assert len(rows) == 1
    assert rows[0].desired_depth == "fundamentals"
    assert rows[0].target_date is None


def test_omitted_target_date_clears_previously_saved_date(client, user_factory):
    _, headers = user_factory()

    saved = client.put("/api/onboarding", headers=headers, json=valid_payload())
    assert saved.status_code == 200, saved.text
    assert saved.json()["preferences"]["target_date"] is not None

    body = valid_payload()
    body.pop("target_date")
    updated = client.put("/api/onboarding", headers=headers, json=body)

    assert updated.status_code == 200, updated.text
    assert updated.json()["preferences"]["target_date"] is None


def test_repeated_put_updates_one_record_instead_of_duplicating(
    client, user_factory, db_session
):
    user, headers = user_factory()

    for minutes in (30, 60, 120):
        response = client.put(
            "/api/onboarding",
            headers=headers,
            json=valid_payload(daily_study_minutes=minutes),
        )
        assert response.status_code == 200, response.text

    count = (
        db_session.query(LearnerPreferences)
        .filter(LearnerPreferences.user_id == user["id"])
        .count()
    )
    assert count == 1


def test_available_days_are_persisted_in_canonical_order(client, user_factory):
    _, headers = user_factory()

    response = client.put(
        "/api/onboarding",
        headers=headers,
        json=valid_payload(available_days=["friday", "monday", "sunday"]),
    )

    assert response.status_code == 200, response.text
    assert response.json()["preferences"]["available_days"] == [
        "monday",
        "friday",
        "sunday",
    ]


def test_deprecated_columns_are_left_null_for_new_records(
    client, user_factory, db_session
):
    user, headers = user_factory()

    response = client.put("/api/onboarding", headers=headers, json=valid_payload())
    assert response.status_code == 200, response.text

    db_session.expire_all()
    stored = (
        db_session.query(LearnerPreferences)
        .filter(LearnerPreferences.user_id == user["id"])
        .one()
    )
    assert stored.primary_goal is None
    assert stored.additional_goals is None
    assert stored.current_proficiency is None
    assert stored.subject == "dsa"


# ---------------------------------------------------------------------------
# Learner isolation
# ---------------------------------------------------------------------------


def test_two_users_have_isolated_preferences(client, user_factory, db_session):
    user_a, headers_a = user_factory(email="preferences-a@example.com")
    user_b, headers_b = user_factory(email="preferences-b@example.com")

    saved_a = client.put(
        "/api/onboarding",
        headers=headers_a,
        json=valid_payload(daily_study_minutes=30),
    )
    assert saved_a.status_code == 200, saved_a.text

    # B has no record and cannot see A's preferences.
    empty_b = client.get("/api/onboarding", headers=headers_b)
    assert empty_b.status_code == 200
    assert empty_b.json() == {"completed": False, "preferences": None}

    saved_b = client.put(
        "/api/onboarding",
        headers=headers_b,
        json=valid_payload(
            desired_depth="fundamentals",
            daily_study_minutes=240,
            available_days=["sunday"],
            target_date=None,
        ),
    )
    assert saved_b.status_code == 200, saved_b.text

    fetched_a = client.get("/api/onboarding", headers=headers_a)
    assert fetched_a.status_code == 200
    preferences_a = fetched_a.json()["preferences"]
    assert preferences_a["daily_study_minutes"] == 30
    assert preferences_a["desired_depth"] == "interview_ready"

    fetched_b = client.get("/api/onboarding", headers=headers_b)
    preferences_b = fetched_b.json()["preferences"]
    assert preferences_b["daily_study_minutes"] == 240
    assert preferences_b["desired_depth"] == "fundamentals"

    rows = db_session.query(LearnerPreferences).all()
    assert len(rows) == 2
    assert {row.user_id for row in rows} == {user_a["id"], user_b["id"]}


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "depth",
    ["fundamentals", "interview_ready"],
)
def test_supported_depth_values_are_accepted(client, user_factory, depth):
    _, headers = user_factory()

    response = client.put(
        "/api/onboarding",
        headers=headers,
        json=valid_payload(desired_depth=depth),
    )

    assert response.status_code == 200, response.text
    assert response.json()["preferences"]["desired_depth"] == depth


@pytest.mark.parametrize(
    "overrides",
    [
        {"desired_depth": "advanced"},
        {"desired_depth": "expert"},
        {"daily_study_minutes": 0},
        {"daily_study_minutes": 9},
        {"daily_study_minutes": 481},
        {"daily_study_minutes": -30},
        {"daily_study_minutes": 60.5},
        {"daily_study_minutes": "sixty"},
        {"available_days": []},
        {"available_days": ["funday"]},
        {"available_days": ["Monday"]},
        {"available_days": ["monday", "monday"]},
        {"primary_goal": "DP"},
        {"additional_goals": ["DIJK"]},
        {"current_proficiency": "beginner"},
        {"subject": "dsa"},
        {"user_id": 999},
        {"unknown_field": "value"},
    ],
)
def test_invalid_payload_is_rejected(client, user_factory, overrides):
    _, headers = user_factory()

    response = client.put(
        "/api/onboarding",
        headers=headers,
        json=valid_payload(**overrides),
    )

    assert response.status_code == 422, response.text


@pytest.mark.parametrize(
    "missing_field",
    ["desired_depth", "daily_study_minutes", "available_days"],
)
def test_missing_required_field_is_rejected(client, user_factory, missing_field):
    _, headers = user_factory()
    body = valid_payload()
    body.pop(missing_field)

    response = client.put("/api/onboarding", headers=headers, json=body)

    assert response.status_code == 422, response.text


def test_target_date_is_optional(client, user_factory):
    _, headers = user_factory()
    body = valid_payload()
    body.pop("target_date")

    response = client.put("/api/onboarding", headers=headers, json=body)

    assert response.status_code == 200, response.text
    assert response.json()["preferences"]["target_date"] is None


def test_today_is_an_acceptable_target_date(client, user_factory):
    _, headers = user_factory()

    response = client.put(
        "/api/onboarding",
        headers=headers,
        json=valid_payload(target_date=date.today().isoformat()),
    )

    assert response.status_code == 200, response.text
    assert response.json()["preferences"]["target_date"] == date.today().isoformat()


@pytest.mark.parametrize(
    "target_date",
    [
        (date.today() - timedelta(days=1)).isoformat(),
        "15/01/2027",
        "not-a-date",
        "2027-13-40",
        20270115,
    ],
)
def test_invalid_target_date_is_rejected(client, user_factory, target_date):
    _, headers = user_factory()

    response = client.put(
        "/api/onboarding",
        headers=headers,
        json=valid_payload(target_date=target_date),
    )

    assert response.status_code == 422, response.text


# ---------------------------------------------------------------------------
# Persistence across sessions/engines and schema migration
# ---------------------------------------------------------------------------


def test_preferences_survive_a_fresh_engine(client, user_factory):
    user, headers = user_factory()
    target = future_date(45)
    saved = client.put(
        "/api/onboarding", headers=headers, json=valid_payload(target_date=target)
    )
    assert saved.status_code == 200, saved.text

    assert settings.test_database_url
    fresh_engine = create_db_engine(settings.test_database_url)
    try:
        with Session(fresh_engine) as fresh_session:
            stored = (
                fresh_session.query(LearnerPreferences)
                .filter(LearnerPreferences.user_id == user["id"])
                .one()
            )
            assert stored.subject == "dsa"
            assert stored.desired_depth == "interview_ready"
            assert stored.daily_study_minutes == 90
            assert stored.available_days == [
                "monday",
                "tuesday",
                "wednesday",
                "thursday",
                "friday",
            ]
            assert stored.target_date == date.today() + timedelta(days=45)
    finally:
        fresh_engine.dispose()


def test_startup_migration_is_idempotent_and_preserves_deprecated_columns(engine):
    apply_startup_migrations(engine)
    apply_startup_migrations(engine)

    inspector = inspect(engine)
    columns = {
        column["name"]: column
        for column in inspector.get_columns("learner_preferences")
    }
    assert "target_date" in columns
    assert columns["target_date"]["nullable"] is True
    assert str(columns["target_date"]["type"]).upper().startswith("DATE")
    for deprecated in ("primary_goal", "additional_goals", "current_proficiency"):
        assert deprecated in columns
        assert columns[deprecated]["nullable"] is True

    with engine.connect() as connection:
        data_type = connection.execute(
            text(
                "select data_type from information_schema.columns "
                "where table_name = 'learner_preferences' "
                "and column_name = 'target_date'"
            )
        ).scalar_one()
    assert data_type == "date"


def test_startup_migration_repairs_legacy_not_null_schema(engine, user_factory):
    """An old NOT NULL schema gains target_date and nullable deprecated cols."""
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE learner_preferences DROP COLUMN IF EXISTS target_date"))
        for name in ("primary_goal", "additional_goals", "current_proficiency"):
            connection.execute(
                text(f"ALTER TABLE learner_preferences ALTER COLUMN {name} SET NOT NULL")
            )

    apply_startup_migrations(engine)

    inspector = inspect(engine)
    columns = {
        column["name"]: column
        for column in inspector.get_columns("learner_preferences")
    }
    assert "target_date" in columns
    for deprecated in ("primary_goal", "additional_goals", "current_proficiency"):
        assert columns[deprecated]["nullable"] is True


# ---------------------------------------------------------------------------
# Learner-model separation
# ---------------------------------------------------------------------------


def test_saving_preferences_does_not_touch_assessment_or_bkt_state(
    client, user_factory, db_session
):
    user, headers = user_factory()

    before = {
        model.__name__: db_session.query(model).count()
        for model in (BKTState, BKTTrace, Response)
    }

    response = client.put(
        "/api/onboarding",
        headers=headers,
        json=valid_payload(desired_depth="interview_ready"),
    )
    assert response.status_code == 200, response.text

    after = {
        model.__name__: db_session.query(model).count()
        for model in (BKTState, BKTTrace, Response)
    }
    assert after == before
    assert (
        db_session.query(BKTState)
        .filter(BKTState.user_id == user["id"])
        .count()
        == 0
    )
    assert (
        db_session.query(LearnerPreferences)
        .filter(LearnerPreferences.user_id == user["id"])
        .count()
        == 1
    )
