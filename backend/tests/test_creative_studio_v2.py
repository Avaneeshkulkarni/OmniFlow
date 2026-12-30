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
            "email": "canva@omniflow.ai",
            "full_name": "Studio Owner",
            "password": "StrongPassword123!",
            "organization_name": "StudioOrg",
            "is_agency": False,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    biz = client.post(
        "/api/v1/businesses",
        headers=headers,
        json={
            "name": "VoltElectronics",
            "industry": "Electronics",
            "business_type": "ecommerce",
            "currency": "INR",
            "autonomy_mode": "approval",
        },
    )
    assert biz.status_code == 201
    return headers, biz.json()["id"]


def test_brand_kit_assets_and_32_templates(client):
    headers, business_id = _setup_business(client)

    brand = client.put(
        f"/api/v1/creative/brand?business_id={business_id}",
        headers=headers,
        json={
            "company_name": "VoltElectronics",
            "brand_colors": ["#0B132B", "#F59E0B"],
            "fonts": ["Inter"],
            "website": "https://voltelectronics.example",
            "contact_info": {"phone": "+91 99999 88888"},
            "brand_tone": "modern luxury",
        },
    )
    assert brand.status_code == 200

    asset = client.post(
        f"/api/v1/creative/brand/assets?business_id={business_id}",
        headers=headers,
        json={
            "asset_type": "logo",
            "name": "volt_logo.png",
            "data_url": "data:image/png;base64,iVBORw0KGgo=",
            "mime_type": "image/png",
        },
    )
    assert asset.status_code == 201

    templates = client.get("/api/v1/creative/templates", headers=headers)
    assert templates.status_code == 200
    tpl_list = templates.json()
    assert len(tpl_list) >= 32
    categories = {t["category"] for t in tpl_list}
    assert {"festival", "business", "industry"}.issubset(categories)

    fav = client.post(f"/api/v1/creative/templates/{tpl_list[0]['id']}/favorite", headers=headers)
    assert fav.status_code == 200
    assert fav.json()["is_favorite"] is True


def test_ai_3_concepts_design_crud_and_social_adaptation(client):
    headers, business_id = _setup_business(client)

    gen = client.post(
        f"/api/v1/creative/generate?business_id={business_id}",
        headers=headers,
        json={
            "prompt": "Create a premium Diwali promotional poster for my electronics company",
            "occasion": "Diwali",
            "offer": "25% Off Smart TVs",
            "language": "en",
            "design_style": "modern luxury",
            "width": 1080,
            "height": 1080,
        },
    )
    assert gen.status_code == 201, gen.text
    concepts = gen.json()["concepts"]
    assert len(concepts) == 3
    assert {c["layout_type"] for c in concepts} == {
        "centered_luxury",
        "hero_split",
        "bold_promo_grid",
    }

    design = client.post(
        f"/api/v1/creative/designs?business_id={business_id}",
        headers=headers,
        json={
            "title": "Diwali Electronics Campaign",
            "pages": [
                {
                    "page_order": 0,
                    "name": "Page 1",
                    "width": 1080,
                    "height": 1080,
                    "background": "#0B132B",
                    "document_json": concepts[0]["document_json"],
                }
            ],
        },
    )
    assert design.status_code == 201
    design_id = design.json()["id"]

    updated = client.put(
        f"/api/v1/creative/designs/{design_id}?business_id={business_id}",
        headers=headers,
        json={"title": "Diwali Electronics v2", "pages": design.json()["pages"]},
    )
    assert updated.status_code == 200

    versions = client.get(
        f"/api/v1/creative/designs/{design_id}/versions?business_id={business_id}", headers=headers
    )
    assert versions.status_code == 200
    assert len(versions.json()) == 1

    variants = client.post(
        f"/api/v1/creative/designs/{design_id}/adapt?business_id={business_id}",
        headers=headers,
        json={"platforms": ["instagram_post", "instagram_story", "linkedin_post"]},
    )
    assert variants.status_code == 200
    assert len(variants.json()) == 3
    assert variants.json()[1]["height"] == 1920
