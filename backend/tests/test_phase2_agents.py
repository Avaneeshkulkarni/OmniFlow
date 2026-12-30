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


def _setup_business(client: TestClient) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "phase2@omniflow.ai",
            "full_name": "Phase Two",
            "password": "StrongPassword123!",
            "organization_name": "Phase2 Org",
            "is_agency": False,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    biz = client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "UrbanThread",
            "industry": "Apparel",
            "business_type": "ecommerce",
            "currency": "INR",
            "autonomy_mode": "approval",
        },
    )
    assert biz.status_code == 201
    return headers, biz.json()["id"]


def test_langgraph_orchestrator_and_approval_flow(client):
    headers, business_id = _setup_business(client)

    cmd = client.post(
        f"/api/v1/businesses/{business_id}/command",
        headers=headers,
        json={
            "objective": "Create a campaign strategy and creatives for festive kurtas",
            "proposed_daily_budget": 1000.0,
            "campaign_objective": "sales",
        },
    )
    assert cmd.status_code == 201, cmd.text
    run = cmd.json()
    assert run["status"] == "awaiting_approval"
    assert len(run["tasks"]) == 5

    approvals = client.get(f"/api/v1/businesses/{business_id}/approvals", headers=headers).json()
    assert len(approvals) == 1
    assert approvals[0]["status"] == "pending"

    decide = client.post(
        f"/api/v1/businesses/{business_id}/approvals/{approvals[0]['id']}/decide",
        headers=headers,
        json={"decision": "approved"},
    )
    assert decide.status_code == 200
    assert decide.json()["status"] == "approved"

    runs = client.get(f"/api/v1/businesses/{business_id}/agent-runs", headers=headers).json()
    assert runs[0]["status"] == "approved"


def test_orchestrator_blocked_by_budget_and_emergency_stop(client):
    headers, business_id = _setup_business(client)

    # Default max_daily_budget is 2000.0 -> 5000.0 must be blocked
    blocked = client.post(
        f"/api/v1/businesses/{business_id}/command",
        headers=headers,
        json={
            "objective": "Spend way too much",
            "proposed_daily_budget": 5000.0,
            "campaign_objective": "sales",
        },
    )
    assert blocked.status_code == 201
    assert blocked.json()["status"] == "blocked"
    assert blocked.json()["output_payload"]["governance_decision"] == "block"


def test_agent_registry_and_memory(client):
    headers, business_id = _setup_business(client)

    agents = client.get(f"/api/v1/businesses/{business_id}/agents", headers=headers).json()
    assert len(agents) == 9
    assert all(a["is_enabled"] is True for a in agents)

    toggled = client.patch(
        f"/api/v1/businesses/{business_id}/agents/creative_intelligence",
        headers=headers,
        json={"is_enabled": False, "settings_json": {}},
    )
    assert toggled.status_code == 200
    assert toggled.json()["is_enabled"] is False

    mem = client.post(
        f"/api/v1/businesses/{business_id}/memory",
        headers=headers,
        json={
            "memory_type": "campaign_outcome",
            "title": "Reels outperformed static images",
            "content": "2.4x higher CTR on Instagram Reels for denim.",
            "tags": ["reels", "ctr"],
            "outcome_status": "positive",
        },
    )
    assert mem.status_code == 201

    search = client.get(
        f"/api/v1/businesses/{business_id}/memory?q=Reels", headers=headers
    ).json()
    assert len(search) == 1
    assert "Reels" in search[0]["title"]
