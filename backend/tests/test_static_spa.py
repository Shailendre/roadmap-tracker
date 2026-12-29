"""T005: in the container, FastAPI serves the built SPA (one deployable, plan R6/R7)."""

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def _spa(tmp_path: Path) -> Path:
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>Learning Tracker</html>")
    (tmp_path / "assets" / "app.js").write_text("console.log('ok')")
    return tmp_path


def test_serves_index_and_assets_when_static_dir_is_set(tmp_path: Path) -> None:
    client = TestClient(create_app(static_dir=_spa(tmp_path)))
    assert "Learning Tracker" in client.get("/").text
    assert client.get("/assets/app.js").status_code == 200


def test_client_side_routes_fall_back_to_index(tmp_path: Path) -> None:
    client = TestClient(create_app(static_dir=_spa(tmp_path)))
    response = client.get("/journal")
    assert response.status_code == 200
    assert "Learning Tracker" in response.text


def test_unknown_api_paths_are_404_not_the_spa(tmp_path: Path) -> None:
    client = TestClient(create_app(static_dir=_spa(tmp_path)))
    assert client.get("/api/does-not-exist").status_code == 404


def test_health_still_works_with_spa_mounted(tmp_path: Path) -> None:
    client = TestClient(create_app(static_dir=_spa(tmp_path)))
    assert client.get("/healthz").json() == {"status": "ok"}
