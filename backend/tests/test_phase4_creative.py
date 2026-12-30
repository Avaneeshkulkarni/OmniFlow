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
            "email": "phase4@omniflow.ai",
            "full_name": "Phase Four",
            "password": "StrongPassword123!",
            "organization_name": "Phase4 Org",
            "is_agency": False,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    biz = client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "AuraJewels",
            "industry": "Jewelry",
            "business_type": "ecommerce",
            "currency": "INR",
            "autonomy_mode": "approval",
        },
    )
    assert biz.status_code == 201
    business_id = biz.json()["id"]

    client.put(
        f"/api/v1/businesses/{business_id}/brand-identity",
        headers=headers,
        json={
            "company_name": "AuraJewels",
            "brand_colors": ["#7C2D12", "#F59E0B"],
            "fonts": ["Inter"],
            "brand_tone": "warm, festive",
            "website": "https://aurajewels.example",
            "contact_info": {"phone": "+91-9876543210"},
        },
    )
    return headers, business_id


def test_creative_poster_variations_and_social_publishing(client):
    headers, business_id = _setup_business(client)

    gen = client.post(
        f"/api/v1/businesses/{business_id}/creatives/generate",
        headers=headers,
        json={
            "prompt": "Create a Diwali greeting poster for my company",
            "asset_type": "poster",
            "template": "festive_celebration",
            "include_company_info": True,
            "event_name": "Diwali",
            "language": "hi",
        },
    )
    assert gen.status_code == 201, gen.text
    asset = gen.json()
    assert asset["is_simulated"] is False
    assert "#7C2D12" in asset["svg_preview"]
    assert "AuraJewels" in asset["svg_preview"]
    assert "aurajewels.example" in asset["svg_preview"]
    assert "+91-9876543210" in asset["svg_preview"]
    assert len(asset["variations"]) == 4

    post = client.post(
        f"/api/v1/businesses/{business_id}/social-posts",
        headers=headers,
        json={
            "creative_asset_id": asset["id"],
            "platform": "instagram",
            "caption": asset["variations"][0]["adapted_caption"],
            "hashtags": asset["variations"][0]["adapted_hashtags"],
        },
    )
    assert post.status_code == 201
    post_id = post.json()["id"]

    pub = client.post(
        f"/api/v1/businesses/{business_id}/social-posts/{post_id}/publish",
        headers=headers,
    )
    assert pub.status_code == 200
    assert pub.json()["status"] == "published_simulated"
    assert pub.json()["is_simulated"] is True

    # Emergency stop blocks publishing
    client.post(f"/api/v1/businesses/{business_id}/emergency-stop?active=true", headers=headers)
    blocked_pub = client.post(
        f"/api/v1/businesses/{business_id}/social-posts/{post_id}/publish",
        headers=headers,
    )
    assert blocked_pub.status_code == 403


def test_festival_calendar(client):
    headers, business_id = _setup_business(client)
    cal = client.get(f"/api/v1/businesses/{business_id}/calendar", headers=headers)
    assert cal.status_code == 200
    events = cal.json()
    assert len(events) >= 5
    assert any(e["name"] == "Diwali" for e in events)
