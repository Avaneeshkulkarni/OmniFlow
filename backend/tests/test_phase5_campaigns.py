import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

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


def _setup_business(client: TestClient, autonomy_mode: str = "autonomous") -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": f"phase5_{autonomy_mode}@omniflow.ai",
            "full_name": "Phase Five",
            "password": "StrongPassword123!",
            "organization_name": f"Phase5_{autonomy_mode}",
            "is_agency": False,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    biz = client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "MetaDemoStore",
            "industry": "Ecommerce",
            "business_type": "ecommerce",
            "currency": "INR",
            "autonomy_mode": autonomy_mode,
        },
    )
    assert biz.status_code == 201
    return headers, biz.json()["id"]


def test_meta_oauth_status_and_demo_connection(client, monkeypatch):
    monkeypatch.setenv("META_APP_ID", "")
    monkeypatch.setenv("META_APP_SECRET", "")
    from app.core.config import get_settings

    get_settings.cache_clear()
    headers, business_id = _setup_business(client)

    oauth = client.get(
        f"/api/v1/businesses/{business_id}/integrations/meta/oauth-url", headers=headers
    )
    assert oauth.status_code == 200
    assert oauth.json()["configured"] is False
    assert "META_APP_ID" in oauth.json()["required_env_vars"]

    demo = client.post(
        f"/api/v1/businesses/{business_id}/integrations/connect-demo", headers=headers
    )
    assert demo.status_code == 201
    assert demo.json()["is_demo"] is True
    assert demo.json()["provider"] == "meta"
    get_settings.cache_clear()


def test_campaign_lifecycle_governance_and_insights(client):
    headers, business_id = _setup_business(client, autonomy_mode="autonomous")
    client.post(f"/api/v1/businesses/{business_id}/integrations/connect-demo", headers=headers)

    # Within autonomous limits -> active simulated campaign
    created = client.post(
        f"/api/v1/businesses/{business_id}/campaigns",
        headers=headers,
        json={"name": "Winter Sale", "objective": "sales", "daily_budget": 1200.0},
    )
    assert created.status_code == 201, created.text
    cmp_data = created.json()
    assert cmp_data["status"] == "active"
    assert cmp_data["is_simulated"] is True

    # Exceeding max_daily_budget (2000) -> 403 blocked
    blocked = client.post(
        f"/api/v1/businesses/{business_id}/campaigns",
        headers=headers,
        json={"name": "Overspend", "objective": "sales", "daily_budget": 9000.0},
    )
    assert blocked.status_code == 403

    # Pause & sync insights
    paused = client.post(
        f"/api/v1/businesses/{business_id}/campaigns/{cmp_data['id']}/pause", headers=headers
    )
    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"

    sync = client.post(
        f"/api/v1/businesses/{business_id}/campaigns/{cmp_data['id']}/sync-insights",
        headers=headers,
    )
    assert sync.status_code == 200
    assert sync.json()["synced"] is True
    assert sync.json()["is_simulated"] is True

    # Emergency stop blocks resume
    client.post(f"/api/v1/businesses/{business_id}/emergency-stop?active=true", headers=headers)
    resumed = client.post(
        f"/api/v1/businesses/{business_id}/campaigns/{cmp_data['id']}/resume", headers=headers
    )
    assert resumed.status_code == 403
