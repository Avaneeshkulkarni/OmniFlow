from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class CommandRequest(BaseModel):
    objective: str = Field(min_length=3, max_length=2000)
    proposed_daily_budget: float = Field(default=1000.0, gt=0)
    campaign_objective: str = Field(default="sales", min_length=2, max_length=60)


class AgentTaskRead(BaseModel):
    id: str
    agent_name: str
    step_order: int
    description: str
    status: str
    output_data: dict[str, Any] | None

    model_config = {"from_attributes": True}


class AgentRunRead(BaseModel):
    id: str
    agent_name: str
    objective: str
    status: str
    input_payload: dict[str, Any]
    output_payload: dict[str, Any] | None
    created_at: datetime
    tasks: list[AgentTaskRead] = []

    model_config = {"from_attributes": True}


class AgentStatusRead(BaseModel):
    name: str
    display_name: str
    description: str
    tools: list[str]
    permissions: list[str]
    is_enabled: bool
    successful_runs: int
    failed_runs: int
    last_execution: datetime | None


class AgentConfigUpdate(BaseModel):
    is_enabled: bool
    settings_json: dict[str, Any] = Field(default_factory=dict)


class ApprovalRequestRead(BaseModel):
    id: str
    agent_run_id: str | None
    action_type: str
    summary: str
    proposed_payload: dict[str, Any]
    estimated_spend: float
    status: str
    created_at: datetime
    decided_at: datetime | None

    model_config = {"from_attributes": True}


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]


class MemoryCreate(BaseModel):
    memory_type: Literal["campaign_outcome", "experiment", "insight", "preference"] = "insight"
    title: str = Field(min_length=2, max_length=255)
    content: str = Field(min_length=2, max_length=5000)
    tags: list[str] = Field(default_factory=list)
    outcome_status: Literal["positive", "negative", "neutral"] = "neutral"


class MemoryRead(MemoryCreate):
    id: str
    business_id: str
    created_at: datetime

    model_config = {"from_attributes": True}
