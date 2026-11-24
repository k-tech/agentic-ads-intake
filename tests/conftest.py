import copy
import os
import subprocess
import sys
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://intake:intake@127.0.0.1:55433/intake_test")
os.environ["PUBLIC_URL"] = "http://localhost:8001"
os.environ["ENVIRONMENT"] = "test"
os.environ["DEV_LOGIN"] = "false"
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.models import Base, engine, Session, Settings, DEFAULTS
from app.auth import issue, current, Principal
from app.main import app


@pytest.fixture(scope="session")
def migrated_database():
    if not engine.url.database.endswith("_test"):
        raise RuntimeError("Tests require a dedicated _test database")
    subprocess.run([str(__import__('pathlib').Path(sys.executable).parent / 'alembic'), 'upgrade', 'head'], check=True)


@pytest.fixture(autouse=True)
def database(migrated_database):
    with engine.begin() as conn:
        tables = ",".join('"' + t.name + '"' for t in Base.metadata.sorted_tables)
        conn.execute(text(f"TRUNCATE {tables} CASCADE"))
    with Session.begin() as db:
        db.add(Settings(id=1, data=copy.deepcopy(DEFAULTS)))
    yield


@pytest.fixture(scope="session")
def app_client():
    with TestClient(app, base_url="http://localhost:8001") as client:
        yield client


@pytest.fixture
def client(app_client):
    app_client.cookies.clear()
    app_client.headers = {"user-agent": "testclient"}
    return app_client


@pytest.fixture
def human(client):
    with Session.begin() as db:
        row, token = issue(db, "kaz@feedmob.com", "test-browser", "session", hours=1)
        id = row.id
    client.cookies.set("intake_session", token)
    client.headers.update({"Origin": "http://localhost:8001", "X-CSRF-Token": id})
    return client


@pytest.fixture
def api_headers():
    with Session.begin() as db:
        row, token = issue(db, "kaz@feedmob.com", "Codex", "api")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def as_human():
    token = current.set(Principal("kaz@feedmob.com", "session", "test", "test"))
    yield
    current.reset(token)


@pytest.fixture
def public_dns(monkeypatch):
    monkeypatch.setattr("app.fetch.socket.getaddrinfo", lambda *a, **k: [(2,1,6,"",("8.8.8.8",443))])
