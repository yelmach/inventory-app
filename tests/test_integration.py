import pytest

pytestmark = pytest.mark.integration


def test_movie_crud_and_filtering_with_postgresql(database_app):
    client = database_app.test_client()
    response = client.post("/api/movies", json={"title": "Alien", "description": "Space"})
    assert response.status_code == 201
    movie = response.json
    movie_url = f"/api/movies/{movie['id']}"

    assert client.get(movie_url).json == movie
    assert client.get("/api/movies").json == [movie]
    assert client.get("/api/movies?title=ALI").json == [movie]
    assert client.get("/api/movies?title=unknown").json == []

    response = client.put(movie_url, json={"title": "Aliens"})
    assert response.status_code == 200
    assert response.json == {**movie, "title": "Aliens"}
    assert client.get(movie_url).json == response.json

    assert client.delete(movie_url).status_code == 200
    assert client.get(movie_url).status_code == 404
    assert client.get("/api/movies").json == []


def test_delete_collection_with_postgresql(database_app):
    client = database_app.test_client()
    for title in ("Alien", "Aliens"):
        assert client.post("/api/movies", json={"title": title, "description": "Space"}).status_code == 201
    response = client.delete("/api/movies")
    assert response.status_code == 200
    assert response.json["deleted_count"] == 2
    assert client.get("/api/movies").json == []
