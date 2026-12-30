from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import decrypt_secret, encrypt_secret
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.business import AutonomyMode, BudgetConstraint, BusinessProfile
from app.models.marketing import MarketingMetric
from app.services.governance import evaluate_campaign_action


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
        yield test_client, TestingSessionLocal
    app.dependency_overrides.clear()


def _register_and_headers(client: TestClient, email: str, org_name: str) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Test Owner",
            "password": "StrongPassword123!",
            "organization_name": org_name,
            "is_agency": False,
        },
    )
    assert resp.status_code == 201, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_auth_flow(client):
    test_client, _ = client
    res = test_client.get("/api/v1/system/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"

    headers = _register_and_headers(test_client, "alice@omniflow.ai", "Alice Retail")
    me_res = test_client.get("/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200
    data = me_res.json()
    assert data["user"]["email"] == "alice@omniflow.ai"
    assert len(data["organizations"]) == 1
    assert data["organizations"][0]["role"] == "owner"

    login_res = test_client.post(
        "/api/v1/auth/login",
        json={"email": "alice@omniflow.ai", "password": "StrongPassword123!"},
    )
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()


def test_tenant_isolation_and_business_onboarding(client):
    test_client, db_factory = client
    alice_headers = _register_and_headers(test_client, "alice2@omniflow.ai", "Alice Brand")
    bob_headers = _register_and_headers(test_client, "bob@omniflow.ai", "Bob Agency")

    biz_res = test_client.post(
        "/api/v1/businesses",
        headers=alice_headers,
        json={
            "name": "Alice Apparel",
            "industry": "Fashion & Apparel",
            "business_type": "ecommerce",
            "currency": "INR",
            "autonomy_mode": "approval",
        },
    )
    assert biz_res.status_code == 201, biz_res.text
    business_id = biz_res.json()["id"]

    # Bob in another org must NOT see Alice's business
    bob_get = test_client.get(f"/api/v1/businesses/{business_id}", headers=bob_headers)
    assert bob_get.status_code == 404

    # Brand identity upsert
    brand_res = test_client.put(
        f"/api/v1/businesses/{business_id}/brand-identity",
        headers=alice_headers,
        json={
            "company_name": "Alice Apparel",
            "brand_colors": ["#0F172A", "#6366F1"],
            "fonts": ["Inter"],
            "brand_tone": "modern, confident",
            "products": ["Kurtas", "Denim"],
        },
    )
    assert brand_res.status_code == 200
    assert brand_res.json()["company_name"] == "Alice Apparel"

    # Dashboard initially reports no live metrics
    dash_empty = test_client.get(
        f"/api/v1/businesses/{business_id}/dashboard", headers=alice_headers
    )
    assert dash_empty.status_code == 200
    assert dash_empty.json()["is_data_simulated"] is True
    assert dash_empty.json()["total_spend"] == 0.0

    # Insert real metric and verify aggregation
    with db_factory() as db:
        biz = db.query(BusinessProfile).filter(BusinessProfile.id == business_id).first()
        db.add(
            MarketingMetric(
                organization_id=biz.organization_id,
                business_id=biz.id,
                metric_date=date(2026, 12, 29),
                channel="meta",
                spend=1000.0,
                impressions=10000,
                clicks=250,
                conversions=20,
                platform_reported_revenue=4000.0,
                is_simulated=False,
            )
        )
        db.commit()

    dash_live = test_client.get(
        f"/api/v1/businesses/{business_id}/dashboard", headers=alice_headers
    )
    assert dash_live.status_code == 200
    d = dash_live.json()
    assert d["is_data_simulated"] is False
    assert d["total_spend"] == 1000.0
    assert d["roas"] == 4.0
    assert d["ctr"] == 2.5


def test_governance_safety_and_encryption():
    secret = "meta_live_token_12345"
    encrypted = encrypt_secret(secret)
    assert encrypted != secret
    assert decrypt_secret(encrypted) == secret

    biz = BusinessProfile(
        organization_id="org-1",
        name="Test",
        industry="Tech",
        autonomy_mode=AutonomyMode.AUTONOMOUS.value,
        emergency_stop=False,
    )
    constraints = BudgetConstraint(
        organization_id="org-1",
        business_id="biz-1",
        max_daily_budget=2000.0,
        max_monthly_budget=50000.0,
        max_campaign_spend=25000.0,
        max_budget_increase_pct=25.0,
        require_approval_above=1500.0,
        allowed_objectives=["sales", "leads"],
    )

    assert evaluate_campaign_action(biz, constraints, daily_budget=1000.0, objective="sales").decision == "allow"
    assert evaluate_campaign_action(biz, constraints, daily_budget=1800.0, objective="sales").decision == "require_approval"
    assert evaluate_campaign_action(biz, constraints, daily_budget=3000.0, objective="sales").decision == "block"
    assert evaluate_campaign_action(biz, constraints, daily_budget=1000.0, objective="unknown").decision == "block"

    biz.emergency_stop = True
    assert evaluate_campaign_action(biz, constraints, daily_budget=500.0, objective="sales").decision == "block"


def test_llm_abstraction_mock_fallback(client):
    test_client, _ = client
    headers = _register_and_headers(test_client, "llm@omniflow.ai", "LLM Org")
    res = test_client.post(
        "/api/v1/system/llm-test",
        headers=headers,
        json={"prompt": "Generate launch strategy for eco-friendly bottles", "provider": "mock"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["provider"] == "mock"
    assert body["is_simulated"] is True
