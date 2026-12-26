from app.models.learner_preferences import LearnerPreferences


def test_roadmap_requires_authentication(client):
    response = client.get("/api/roadmap")
    assert response.status_code == 401


def test_roadmap_returns_canonical_curriculum_for_authenticated_learner(client, user_factory):
    _, headers = user_factory()
    response = client.get("/api/roadmap", headers=headers)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["curriculum"] == "interview_ready"
    assert data["concepts_in_scope"] == 10
    assert len([concept for stage in data["stages"] for concept in stage["concepts"]]) == 10
    assert data["next_action"] == "assessment"
    assert data["next_concept_id"] == "ARR"
    assert data["schedule"]["available"] is False


def test_fundamentals_roadmap_excludes_target_application_concepts(client, user_factory, db_session):
    user, headers = user_factory()
    db_session.add(LearnerPreferences(
        user_id=user["id"],
        subject="dsa",
        desired_depth="fundamentals",
        daily_study_minutes=45,
        available_days=["monday", "wednesday", "friday"],
        target_date=None,
    ))
    db_session.commit()
    response = client.get("/api/roadmap", headers=headers)
    assert response.status_code == 200, response.text
    data = response.json()
    concepts = {concept["id"] for stage in data["stages"] for concept in stage["concepts"]}
    assert data["curriculum"] == "fundamentals"
    assert data["concepts_in_scope"] == 8
    assert "DP" not in concepts and "DIJK" not in concepts
    assert data["schedule"]["available"] is True
    assert data["schedule"]["available_days"] == ["monday", "wednesday", "friday"]


def test_roadmap_data_is_scoped_to_authenticated_learner(client, user_factory):
    _, first_headers = user_factory()
    _, second_headers = user_factory()
    first = client.get("/api/roadmap", headers=first_headers).json()
    second = client.get("/api/roadmap", headers=second_headers).json()
    assert first == second
    assert first["next_concept_id"] == "ARR"
