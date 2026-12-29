from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ExperimentVariantInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    impressions: int = Field(ge=0, default=0)
    clicks: int = Field(ge=0, default=0)
    conversions: int = Field(ge=0, default=0)
    spend: float = Field(ge=0.0, default=0.0)


class ExperimentCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    hypothesis: str = Field(min_length=5, max_length=1000)
    experiment_type: Literal["ab_test", "creative", "audience", "budget"] = "ab_test"
    min_sample_size: int = Field(default=100, ge=10)
    variants: list[ExperimentVariantInput] = Field(min_length=2, max_length=4)


class ExperimentVariantRead(ExperimentVariantInput):
    id: str

    model_config = {"from_attributes": True}


class ExperimentRead(BaseModel):
    id: str
    name: str
    hypothesis: str
    experiment_type: str
    success_metric: str
    min_sample_size: int
    status: str
    winner_variant_id: str | None
    p_value: float | None
    conclusion_note: str | None
    created_at: datetime
    variants: list[ExperimentVariantRead] = []

    model_config = {"from_attributes": True}


class OptimizationRead(BaseModel):
    id: str
    title: str
    what_happened: str
    why_it_happened: str
    evidence: dict[str, Any]
    proposed_action: str
    expected_outcome: str
    risks: str
    confidence_score: float
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SandboxScenarioInput(BaseModel):
    name: str
    daily_budget: float = Field(gt=0)
    campaigns_count: int = Field(ge=1, default=1)
    days: int = Field(ge=1, le=90, default=30)


class SandboxRequest(BaseModel):
    scenarios: list[SandboxScenarioInput] = Field(min_length=1, max_length=5)
