from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class IntelligenceGenerateRequest(BaseModel):
    focus_area: str = Field(default="market overview and growth opportunities", max_length=300)


class IntelligenceReportRead(BaseModel):
    id: str
    title: str
    market_summary: str
    opportunity_score: float
    swot_analysis: dict[str, list[str]]
    trends: list[str]
    sources: list[dict[str, Any]]
    is_simulated: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AudienceSegmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    demographics: str = Field(min_length=2, max_length=1000)
    pain_points: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)
    recommended_channels: list[str] = Field(default_factory=list)


class AudienceSegmentRead(AudienceSegmentCreate):
    id: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CompetitorCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    website_url: str | None = None
    positioning: str = Field(min_length=2, max_length=2000)
    messaging_notes: str | None = None
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    source_url: str | None = None


class CompetitorRead(CompetitorCreate):
    id: str
    researched_at: datetime

    model_config = {"from_attributes": True}


class StrategyGenerateRequest(BaseModel):
    objective: str = Field(default="sales", min_length=2, max_length=80)
    monthly_budget: float = Field(gt=0)
    target_audience_summary: str = Field(default="Core target buyers", max_length=500)


class MarketingStrategyRead(BaseModel):
    id: str
    title: str
    objective: str
    monthly_budget: float
    channel_allocation: list[dict[str, Any]]
    funnel_design: dict[str, Any]
    campaign_calendar: list[dict[str, Any]]
    assumptions: list[str]
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ReportGenerateRequest(BaseModel):
    report_type: Literal["daily", "weekly", "monthly"] = "weekly"


class MarketingReportRead(BaseModel):
    id: str
    report_type: str
    title: str
    summary: str
    metrics_snapshot: dict[str, Any]
    recommendations: list[str]
    is_simulated: bool
    created_at: datetime

    model_config = {"from_attributes": True}
