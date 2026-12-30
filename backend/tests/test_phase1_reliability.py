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


def test_request_id_header_and_idempotency_key(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "idem@omniflow.ai",
            "full_name": "Idem User",
            "password": "StrongPassword123!",
            "organization_name": "IdemOrg",
            "is_agency": False,
        },
    )
    assert reg.status_code == 201
    assert "X-Request-Id" in reg.headers
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    biz = client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "IdemStore",
            "industry": "Retail",
            "business_type": "ecommerce",
            "currency": "INR",
            "autonomy_mode": "autonomous",
        },
    ).json()
    business_id = biz["id"]

    # Send same campaign creation twice with same Idempotency-Key -> must create only 1 campaign
    idem_headers = {**headers, "Idempotency-Key": "cmp-create-001"}
    r1 = client.post(
        f"/api/v1/businesses/{business_id}/campaigns",
        headers=idem_headers,
        json={"name": "Idem Campaign", "objective": "sales", "daily_budget": 1000},
    )
    r2 = client.post(
        f"/api/v1/businesses/{business_id}/campaigns",
        headers=idem_headers,
        json={"name": "Idem Campaign", "objective": "sales", "daily_budget": 1000},
    )
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["id"] == r2.json()["id"]

    campaigns = client.get(f"/api/v1/businesses/{business_id}/campaigns", headers=headers).json()
    assert len(campaigns) == 1

    # BudgetConstraint update & read
    put_bud = client.put(
        f"/api/v1/businesses/{business_id}/budget-constraints",
        headers=headers,
        json={
            "max_daily_budget": 3000,
            "max_monthly_budget": 90000,
            "max_campaign_spend": 45000,
            "max_budget_increase_pct": 25,
            "require_approval_above": 2500,
            "allowed_objectives": ["sales", "leads"],
        },
    )
    assert put_bud.status_code == 200
    assert put_bud.json()["max_daily_budget"] == 3000
