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
            "email": "phase3@omniflow.ai",
            "full_name": "Phase Three",
            "password": "StrongPassword123!",
            "organization_name": "Phase3 Org",
            "is_agency": False,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    biz = client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "EcoSip",
            "industry": "Sustainable Goods",
            "business_type": "ecommerce",
            "currency": "INR",
            "autonomy_mode": "approval",
        },
    )
    assert biz.status_code == 201
    return headers, biz.json()["id"]


def test_intelligence_audiences_and_competitors(client):
    headers, business_id = _setup_business(client)

    intel = client.post(
        f"/api/v1/businesses/{business_id}/intelligence/generate",
        headers=headers,
        json={"focus_area": "D2C bottle launch"},
    )
    assert intel.status_code == 201
    data = intel.json()
    assert data["is_simulated"] is True
    assert "strengths" in data["swot_analysis"]
    assert len(data["sources"]) >= 1

    audiences = client.get(f"/api/v1/businesses/{business_id}/audiences", headers=headers).json()
    assert len(audiences) == 1

    comp = client.post(
        f"/api/v1/businesses/{business_id}/competitors",
        headers=headers,
        json={
            "name": "HydroBrand",
            "website_url": "https://example.com",
            "positioning": "Premium insulated steel bottles",
        },
    )
    assert comp.status_code == 201
    assert comp.json()["name"] == "HydroBrand"

    compared = client.post(
        f"/api/v1/businesses/{business_id}/competitors/compare", headers=headers
    )
    assert compared.status_code == 200
    assert len(compared.json()["comparisons"]) >= 1
    assert "winning_angle" in compared.json()["comparisons"][0]


def test_strategy_budget_cap_and_reports(client):
    headers, business_id = _setup_business(client)

    # Default max_monthly_budget is 50000 -> requesting 120000 must cap to 50000
    strat = client.post(
        f"/api/v1/businesses/{business_id}/strategies/generate",
        headers=headers,
        json={
            "objective": "sales",
            "monthly_budget": 120000,
            "target_audience_summary": "Eco-conscious millennials",
        },
    )
    assert strat.status_code == 201
    s = strat.json()
    assert s["monthly_budget"] == 50000.0
    assert len(s["channel_allocation"]) == 3
    assert len(s["campaign_calendar"]) == 4

    rep = client.post(
        f"/api/v1/businesses/{business_id}/reports/generate",
        headers=headers,
        json={"report_type": "weekly"},
    )
    assert rep.status_code == 201
    assert rep.json()["is_simulated"] is True
    assert rep.json()["metrics_snapshot"]["spend"] == 0.0
