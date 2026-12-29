from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    organization_name: str = Field(min_length=2, max_length=255)
    is_agency: bool = False


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    is_active: bool

    model_config = {"from_attributes": True}


class OrganizationRead(BaseModel):
    id: str
    name: str
    slug: str
    plan_tier: str
    is_agency: bool
    role: str


class MeResponse(BaseModel):
    user: UserRead
    organizations: list[OrganizationRead]


class BusinessCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    industry: str = Field(min_length=2, max_length=120)
    business_type: str = "ecommerce"
    website_url: str | None = None
    description: str | None = None
    currency: str = "INR"
    timezone: str = "Asia/Kolkata"
    autonomy_mode: Literal["advisory", "approval", "autonomous"] = "approval"


class BusinessRead(BaseModel):
    id: str
    organization_id: str
    name: str
    industry: str
    business_type: str
    website_url: str | None
    description: str | None
    currency: str
    timezone: str
    autonomy_mode: str
    emergency_stop: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class BrandIdentityUpsert(BaseModel):
    company_name: str = Field(min_length=1, max_length=255)
    logo_url: str | None = None
    brand_colors: list[str] = Field(default_factory=list)
    fonts: list[str] = Field(default_factory=list)
    brand_guidelines: str | None = None
    website: str | None = None
    products: list[str] = Field(default_factory=list)
    services: list[str] = Field(default_factory=list)
    contact_info: dict[str, Any] = Field(default_factory=dict)
    brand_tone: str = "professional"
    target_customers: str | None = None
    preferred_creative_styles: list[str] = Field(default_factory=list)


class BrandIdentityRead(BrandIdentityUpsert):
    id: str
    business_id: str
    organization_id: str

    model_config = {"from_attributes": True}


class BudgetConstraintUpsert(BaseModel):
    max_daily_budget: float = Field(gt=0)
    max_monthly_budget: float = Field(gt=0)
    max_campaign_spend: float = Field(gt=0)
    max_budget_increase_pct: float = Field(ge=0, le=500)
    require_approval_above: float = Field(ge=0)
    allowed_objectives: list[str] = Field(default_factory=lambda: ["sales", "leads", "traffic"])


class BudgetConstraintRead(BudgetConstraintUpsert):
    id: str
    business_id: str
    organization_id: str

    model_config = {"from_attributes": True}


class DashboardSummary(BaseModel):
    business_id: str
    is_data_simulated: bool
    data_notice: str
    total_spend: float
    impressions: int
    clicks: int
    conversions: int
    ctr: float
    cpc: float
    cpa: float
    roas: float
    active_campaigns: int
    pending_approvals: int
    emergency_stop: bool
    autonomy_mode: str
    recent_audit_actions: list[dict[str, Any]]


class LLMTestRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)
    provider: Literal["mock", "gemini", "openai"] | None = None


class LLMTestResponse(BaseModel):
    provider: str
    model: str
    is_simulated: bool
    content: str
