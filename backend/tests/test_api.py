from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.services.auth_service import ensure_demo_user
from ml_pipeline.train_model import train


@pytest.fixture()
def client(tmp_path, monkeypatch):
    model_path = tmp_path / "model.joblib"
    train(model_path=model_path)
    monkeypatch.setattr("app.services.prediction_service.settings.model_path", str(model_path))
    monkeypatch.setattr("app.services.prediction_service._model", None)

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    ensure_demo_user(db)
    db.close()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def auth_header(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/auth/login",
        json={"email": "demo@student.com", "password": "demo123"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health(client: TestClient):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_login_and_me(client: TestClient):
    headers = auth_header(client)
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "demo@student.com"


def test_protected_predict_requires_auth(client: TestClient):
    response = client.post(
        "/api/predict",
        json={
            "study_hours": 4,
            "attendance": 80,
            "previous_score": 70,
            "sleep_hours": 7,
            "assignments_completed": 8,
        },
    )
    assert response.status_code == 401


def test_predict_and_history(client: TestClient):
    headers = auth_header(client)
    payload = {
        "study_hours": 5,
        "attendance": 88,
        "previous_score": 75,
        "sleep_hours": 7.5,
        "assignments_completed": 10,
    }
    predict = client.post("/api/predict", headers=headers, json=payload)
    assert predict.status_code == 200
    body = predict.json()
    assert 0 <= body["predicted_score"] <= 100
    assert body["category"] in {"Excellent", "Good", "Average", "Needs_Improvement"}
    assert body["remark"]

    history = client.get("/api/predictions", headers=headers)
    assert history.status_code == 200
    rows = history.json()
    assert len(rows) >= 1
    assert rows[0]["id"] == body["id"]


def test_validation_rejects_out_of_range(client: TestClient):
    headers = auth_header(client)
    response = client.post(
        "/api/predict",
        headers=headers,
        json={
            "study_hours": 40,
            "attendance": 80,
            "previous_score": 70,
            "sleep_hours": 7,
            "assignments_completed": 8,
        },
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("extension", "content_type"),
    [
        ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        ("csv", "text/csv"),
        ("json", "application/json"),
        ("tsv", "text/tab-separated-values"),
    ],
)
def test_dirty_upload_is_cleaned_and_predicted(
    client: TestClient,
    extension: str,
    content_type: str,
):
    headers = auth_header(client)
    dataset = Path(__file__).parents[1] / "ml_pipeline" / "data" / f"dirty_students.{extension}"
    with dataset.open("rb") as file_handle:
        response = client.post(
            "/api/predict/upload",
            headers=headers,
            files={
                "file": (
                    dataset.name,
                    file_handle,
                    content_type,
                )
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["total_rows"] == 50
    assert len(body["cleaned_rows"]) == 50
    for row in body["cleaned_rows"]:
        assert 0 <= row["study_hours"] <= 16
        assert 0 <= row["attendance"] <= 100
        assert 0 <= row["previous_score"] <= 100
        assert 0 <= row["sleep_hours"] <= 14
        assert 0 <= row["assignments_completed"] <= 20
        assert 0 <= row["predicted_score"] <= 100


def test_register_duplicate_email(client: TestClient):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Another Demo",
            "email": "demo@student.com",
            "password": "demo123",
        },
    )
    assert response.status_code == 400
