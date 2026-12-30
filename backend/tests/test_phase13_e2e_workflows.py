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


def test_full_interconnected_e2e_marketing_lifecycle(client):
    # 1. Register + Onboard + Brand Kit
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e@omniflow.ai",
            "full_name": "E2E Owner",
            "password": "StrongPassword123!",
            "organization_name": "E2E Commerce",
            "is_agency": False,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    biz_id = client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "ApexWear",
            "industry": "Apparel",
            "business_type": "ecommerce",
            "currency": "INR",
            "autonomy_mode": "autonomous",
        },
    ).json()["id"]

    # 2. Intelligence -> Strategy -> Creative Studio -> Social Draft & Publish
    intel = client.post(
        f"/api/v1/businesses/{biz_id}/intelligence/generate",
        headers=headers,
        json={"focus_area": "Winter Jacket Launch"},
    )
    assert intel.status_code == 201

    strat = client.post(
        f"/api/v1/businesses/{biz_id}/strategies/generate",
        headers=headers,
        json={"objective": "sales", "monthly_budget": 40000, "target_audience_summary": "18-35"},
    )
    assert strat.status_code == 201

    cap = client.post(
        f"/api/v1/businesses/{biz_id}/social-posts/generate-caption",
        headers=headers,
        json={"platform": "instagram", "topic": "Winter Jacket Drop"},
    )
    assert cap.status_code == 200
    post_id = client.post(
        f"/api/v1/businesses/{biz_id}/social-posts",
        headers=headers,
        json={"platform": "instagram", "caption": cap.json()["caption"], "hashtags": ["#ApexWear"]},
    ).json()["id"]
    assert client.patch(
        f"/api/v1/businesses/{biz_id}/social-posts/{post_id}",
        headers=headers,
        json={"caption": "Edited Winter Jacket Drop!"},
    ).status_code == 200
    assert client.post(
        f"/api/v1/businesses/{biz_id}/social-posts/{post_id}/publish", headers=headers
    ).json()["status"] == "published_simulated"

    # 3. Demo Ad Account -> Campaign -> Sync Insights -> Date-filtered Analytics -> Optimization
    client.post(f"/api/v1/businesses/{biz_id}/integrations/connect-demo", headers=headers)
    cmp_id = client.post(
        f"/api/v1/businesses/{biz_id}/campaigns",
        headers={**headers, "Idempotency-Key": "e2e-cmp-1"},
        json={"name": "Apex Winter", "objective": "sales", "daily_budget": 1000},
    ).json()["id"]
    client.post(f"/api/v1/businesses/{biz_id}/campaigns/{cmp_id}/sync-insights", headers=headers)

    ana = client.get(
        f"/api/v1/businesses/{biz_id}/analytics?start_date=2020-01-01&end_date=2030-01-01",
        headers=headers,
    )
    assert ana.status_code == 200
    assert len(ana.json()["channels"]) == 1
    assert "cpm" in ana.json()["channels"][0]

    # 4. Experiment -> Evaluate -> Auto-recorded in Marketing Memory
    exp_id = client.post(
        f"/api/v1/businesses/{biz_id}/experiments",
        headers=headers,
        json={
            "name": "Apex CTA Test",
            "hypothesis": "Shop Now beats Learn More",
            "experiment_type": "creative",
            "min_sample_size": 100,
            "variants": [
                {"name": "Learn More", "impressions": 5000, "clicks": 500, "conversions": 15, "spend": 500},
                {"name": "Shop Now", "impressions": 5000, "clicks": 500, "conversions": 55, "spend": 500},
            ],
        },
    ).json()["id"]
    eval_res = client.post(
        f"/api/v1/businesses/{biz_id}/experiments/{exp_id}/evaluate", headers=headers
    )
    assert eval_res.json()["status"] == "concluded"

    memories = client.get(f"/api/v1/businesses/{biz_id}/memory?q=Apex", headers=headers).json()
    assert len(memories) >= 1

    # 5. Report generation
    rep = client.post(
        f"/api/v1/businesses/{biz_id}/reports/generate",
        headers=headers,
        json={"report_type": "weekly"},
    )
    assert rep.status_code == 201
