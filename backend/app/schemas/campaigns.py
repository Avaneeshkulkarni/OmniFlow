from datetime import datetime

from pydantic import BaseModel, Field


class ConnectedAccountRead(BaseModel):
    id: str
    provider: str
    account_type: str
    external_account_id: str
    account_name: str
    is_demo: bool
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MetaOAuthStatus(BaseModel):
    configured: bool
    oauth_url: str | None = None
    required_env_vars: list[str]


class CampaignCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    objective: str = Field(default="sales", min_length=2, max_length=80)
    daily_budget: float = Field(gt=0)
    provider: str = "meta"


class CampaignRead(BaseModel):
    id: str
    provider: str
    external_campaign_id: str | None
    name: str
    objective: str
    daily_budget: float
    status: str
    is_simulated: bool
    created_at: datetime

    model_config = {"from_attributes": True}
