from unittest.mock import Mock

import pytest
from sqlalchemy.exc import SQLAlchemyError

from app import movie_repository
from app.database import db

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("payload", [
    {}, [], {"title": "A"}, {"description": "B"},
    {"title": " ", "description": "B"},
    {"title": "A", "description": None},
    {"title": "A" * 256, "description": "B"},
])
def test_rejects_invalid_movie(client, monkeypatch, payload):
    create = Mock()
    monkeypatch.setattr(movie_repository, "create", create)
    response = client.post("/api/movies", json=payload)
    assert response.status_code == 400
    assert "error" in response.json
    create.assert_not_called()


@pytest.mark.parametrize("content_type,body", [
    ("text/plain", "hello"), ("application/json", "{"),
])
def test_rejects_non_json_or_malformed_json(client, content_type, body):
    assert client.post("/api/movies", data=body, content_type=content_type).status_code == 400


def test_create_trims_fields_and_returns_created_movie(client, monkeypatch):
    movie = {"id": 7, "title": "Alien", "description": "Space"}
    create = Mock(return_value=Mock(to_dict=Mock(return_value=movie)))
    monkeypatch.setattr(movie_repository, "create", create)
    response = client.post("/api/movies", json={"title": " Alien ", "description": " Space "})
    assert response.status_code == 201
    assert response.json == movie
    create.assert_called_once_with("Alien", "Space")


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_missing_movie_returns_404(client, monkeypatch, method):
    monkeypatch.setattr(movie_repository, "get_by_id", Mock(return_value=None))
    response = client.open("/api/movies/999", method=method, json={"title": "Alien"})
    assert response.status_code == 404
    assert response.json == {"error": "Movie not found"}


def test_empty_update_is_rejected(client, monkeypatch):
    monkeypatch.setattr(movie_repository, "get_by_id", Mock(return_value=Mock()))
    update = Mock()
    monkeypatch.setattr(movie_repository, "update", update)
    assert client.put("/api/movies/1", json={}).status_code == 400
    update.assert_not_called()


def test_empty_title_filter_is_rejected(client):
    assert client.get("/api/movies?title=%20").status_code == 400


def test_database_error_rolls_back_and_returns_500(client, monkeypatch):
    monkeypatch.setattr(movie_repository, "get_all", Mock(side_effect=SQLAlchemyError("test failure")))
    session = Mock()
    monkeypatch.setattr(db, "session", session)
    response = client.get("/api/movies")
    assert response.status_code == 500
    assert response.json == {"error": "Database operation failed"}
    session.rollback.assert_called_once()
