from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.user import User
from app.services.auth_service import create_access_token, verify_password


def test_signup_login_and_authenticated_profile(client):
    signup = client.post(
        "/api/auth/signup",
        json={
            "name": "Ada Learner",
            "email": "Ada.Learner@Example.com",
            "password": "correct-horse-battery",
        },
    )
    assert signup.status_code == 200, signup.text
    body = signup.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "ada.learner@example.com"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]

    login = client.post(
        "/api/auth/login",
        json={"email": "  ADA.LEARNER@example.com ", "password": "correct-horse-battery"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "ada.learner@example.com"


def test_duplicate_email_is_rejected_case_insensitively(client):
    payload = {
        "name": "First",
        "email": "duplicate@example.com",
        "password": "correct-horse-battery",
    }
    assert client.post("/api/auth/signup", json=payload).status_code == 200

    duplicate = client.post(
        "/api/auth/signup",
        json={**payload, "email": "DUPLICATE@example.com"},
    )
    assert duplicate.status_code == 409


def test_password_is_stored_as_an_argon2_hash(client, db_session: Session):
    email = "hash-check@example.com"
    password = "correct-horse-battery"
    response = client.post(
        "/api/auth/signup",
        json={"name": "Hash Check", "email": email, "password": password},
    )
    assert response.status_code == 200

    user = db_session.query(User).filter(User.email == email).one()
    assert user.password_hash != password
    assert user.password_hash.startswith("$argon2")
    assert verify_password(password, user.password_hash)
    assert not verify_password("wrong-password", user.password_hash)


def test_incorrect_password_is_rejected(client):
    client.post(
        "/api/auth/signup",
        json={
            "name": "Login Check",
            "email": "login-check@example.com",
            "password": "correct-horse-battery",
        },
    )
    response = client.post(
        "/api/auth/login",
        json={"email": "login-check@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_missing_token_is_rejected_with_401(client):
    response = client.get("/api/assessments")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_invalid_token_is_rejected(client):
    response = client.get(
        "/api/assessments",
        headers={"Authorization": "Bearer definitely-not-a-jwt"},
    )
    assert response.status_code == 401


def test_expired_token_is_rejected(client, user_factory):
    user, _ = user_factory()
    expired = create_access_token(user["id"], expires_minutes=-1)
    response = client.get(
        "/api/assessments",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert response.status_code == 401


def test_learners_have_independent_question_histories(client, user_factory, questions):
    key_by_id = {question.id: question for question in questions}
    _, headers_a = user_factory(email="isolation-a@example.com")
    _, headers_b = user_factory(email="isolation-b@example.com")

    first_a = client.get("/api/assessments", headers=headers_a)
    assert first_a.status_code == 200
    question_a = first_a.json()["question"]
    assert question_a is not None

    submit = client.post(
        "/api/assessments/submit",
        headers=headers_a,
        json={
            "question_id": question_a["id"],
            "answer": key_by_id[question_a["id"]].answer.expected,
            "request_id": "11111111-1111-4111-8111-111111111111",
        },
    )
    assert submit.status_code == 200, submit.text

    first_b = client.get("/api/assessments", headers=headers_b)
    assert first_b.status_code == 200
    assert first_b.json()["question"]["id"] == question_a["id"]

    # Learner A now moves to a different unseen question.
    second_a = client.get("/api/assessments", headers=headers_a)
    assert second_a.status_code == 200
    assert second_a.json()["question"]["id"] != question_a["id"]
