import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.agents.orchestrator import classify_intent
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


@pytest.mark.parametrize(
    "prompt,expected_intent",
    [
        ("Research competitors and SWOT for our shoe brand", "intelligence_research"),
        ("Analyze target audience personas for SaaS", "intelligence_research"),
        ("Build a Q1 marketing strategy and funnel", "strategy_planning"),
        ("Create a 4-week content calendar", "strategy_planning"),
        ("Design a Diwali poster for our store", "creative_generation"),
        ("Write ad copy and banner concepts", "creative_generation"),
        ("Why did my ROAS and CTR drop this week?", "analytics_reporting"),
        ("Show campaign performance metrics", "analytics_reporting"),
        ("Optimize budget and detect creative fatigue", "optimization_review"),
        ("Find opportunities to reduce cost", "optimization_review"),
        ("What worked in our previous campaigns?", "memory_query"),
        ("Show past experiment history", "memory_query"),
        ("Launch ad campaign with 1000 daily budget", "campaign_launch"),
        ("Run meta ads for winter collection", "campaign_launch"),
        ("Create a campaign and generate 5 creatives with strategy", "full_autonomous_pipeline"),
        ("Help me grow my business online", "full_autonomous_pipeline"),
    ],
)
def test_16_distinct_intent_classifications(prompt: str, expected_intent: str):
    assert classify_intent(prompt) == expected_intent


def test_selective_agent_routing_does_not_invoke_unrelated_agents(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "router@omniflow.ai",
            "full_name": "Router",
            "password": "StrongPassword123!",
            "organization_name": "RouterOrg",
            "is_agency": False,
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    biz = client.post(
        "/api/v1/businesses",
        headers=headers,
        json={"name": "RouteBrand", "industry": "Tech", "business_type": "saas", "currency": "INR"},
    ).json()

    # Analytics query should invoke marketing_memory -> analytics -> safety_governance (NOT creative/strategy)
    res = client.post(
        f"/api/v1/businesses/{biz['id']}/command",
        headers=headers,
        json={"objective": "Why did my ROAS and CTR drop?", "proposed_daily_budget": 1000},
    )
    assert res.status_code == 201, res.text
    run = res.json()
    assert run["status"] == "completed"
    assert run["output_payload"]["intent"] == "analytics_reporting"
    invoked = {t["agent_name"] for t in run["tasks"]}
    assert "analytics" in invoked
    assert "creative_intelligence" not in invoked
    assert "marketing_strategy" not in invoked
