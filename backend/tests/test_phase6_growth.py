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
            "email": "phase6@omniflow.ai",
            "full_name": "Phase Six",
            "password": "StrongPassword123!",
            "organization_name": "Phase6 Org",
            "is_agency": False,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    biz = client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "GrowthLab",
            "industry": "SaaS",
            "business_type": "saas",
            "currency": "INR",
            "autonomy_mode": "approval",
        },
    )
    assert biz.status_code == 201
    return headers, biz.json()["id"]


def test_experiment_statistical_significance_and_inconclusive_guard(client):
    headers, business_id = _setup_business(client)

    # Small sample -> must be inconclusive even if B has higher observed rate
    small = client.post(
        f"/api/v1/businesses/{business_id}/experiments",
        headers=headers,
        json={
            "name": "Small Sample Test",
            "hypothesis": "B converts better",
            "experiment_type": "ab_test",
            "min_sample_size": 100,
            "variants": [
                {"name": "A", "impressions": 100, "clicks": 10, "conversions": 1, "spend": 50},
                {"name": "B", "impressions": 100, "clicks": 10, "conversions": 5, "spend": 50},
            ],
        },
    ).json()
    eval_small = client.post(
        f"/api/v1/businesses/{business_id}/experiments/{small['id']}/evaluate",
        headers=headers,
    )
    assert eval_small.status_code == 200
    assert eval_small.json()["status"] == "inconclusive"
    assert eval_small.json()["winner_variant_id"] is None

    # Large statistically significant sample -> concluded winner
    sig = client.post(
        f"/api/v1/businesses/{business_id}/experiments",
        headers=headers,
        json={
            "name": "Significant Test",
            "hypothesis": "B converts significantly better",
            "experiment_type": "creative",
            "min_sample_size": 100,
            "variants": [
                {"name": "A", "impressions": 5000, "clicks": 500, "conversions": 20, "spend": 500},
                {"name": "B", "impressions": 5000, "clicks": 500, "conversions": 65, "spend": 500},
            ],
        },
    ).json()
    eval_sig = client.post(
        f"/api/v1/businesses/{business_id}/experiments/{sig['id']}/evaluate",
        headers=headers,
    )
    assert eval_sig.status_code == 200
    assert eval_sig.json()["status"] == "concluded"
    assert eval_sig.json()["p_value"] < 0.05
    assert eval_sig.json()["winner_variant_id"] is not None


def test_optimization_sandbox_and_analytics(client):
    headers, business_id = _setup_business(client)

    ana = client.get(f"/api/v1/businesses/{business_id}/analytics", headers=headers)
    assert ana.status_code == 200
    assert "attribution_note" in ana.json()

    opts = client.post(
        f"/api/v1/businesses/{business_id}/optimizations/analyze", headers=headers
    )
    assert opts.status_code == 201
    rec = opts.json()[0]
    assert "what_happened" in rec
    assert "why_it_happened" in rec
    assert "risks" in rec

    sandbox = client.post(
        f"/api/v1/businesses/{business_id}/sandbox/simulate",
        headers=headers,
        json={
            "scenarios": [
                {"name": "Strategy A", "daily_budget": 1000, "campaigns_count": 1, "days": 30},
                {"name": "Strategy B", "daily_budget": 1000, "campaigns_count": 2, "days": 30},
            ]
        },
    )
    assert sandbox.status_code == 200
    assert sandbox.json()["is_assumption_based"] is True
    assert len(sandbox.json()["scenarios"]) == 2
