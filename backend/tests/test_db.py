import pytest
from fastapi.testclient import TestClient

from api.main import app
from core.config import get_settings
from db import client as db


def test_health_db_returns_503_when_ping_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    async def failing_ping() -> None:
        raise ConnectionError("cannot reach mongodb://user:secret@host")

    monkeypatch.setattr(db, "ping", failing_ping)

    with TestClient(app) as client:
        response = client.get("/health/db")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "detail": "ConnectionError"}
    assert "secret" not in response.text


@pytest.mark.integration
@pytest.mark.skipif(get_settings().mongodb_uri is None, reason="MONGODB_URI not set")
def test_health_db_pings_real_atlas() -> None:
    # `with` runs the app's startup and shutdown, so the client is closed after.
    with TestClient(app) as client:
        response = client.get("/health/db")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
