from dataclasses import dataclass


@dataclass(frozen=True)
class AgentDefinition:
    name: str
    display_name: str
    description: str
    tools: list[str]
    permissions: list[str]


AGENT_REGISTRY: list[AgentDefinition] = [
    AgentDefinition(
        name="central_orchestrator",
        display_name="Central Orchestrator",
        description="Decomposes objectives into task DAGs, coordinates agents, and enforces autonomy modes.",
        tools=["task_planner", "state_checkpoint", "approval_router"],
        permissions=["read:all", "dispatch:agents"],
    ),
    AgentDefinition(
        name="marketing_intelligence",
        display_name="Marketing Intelligence",
        description="Researches markets, customer segments, SWOT, and competitor positioning with traceable sources.",
        tools=["market_research", "persona_builder", "competitor_analyzer"],
        permissions=["read:business", "write:intelligence_reports"],
    ),
    AgentDefinition(
        name="marketing_strategy",
        display_name="Marketing Strategy",
        description="Converts business goals and budgets into executable channel, funnel, and calendar plans.",
        tools=["channel_selector", "budget_allocator", "calendar_planner"],
        permissions=["read:intelligence", "write:strategies"],
    ),
    AgentDefinition(
        name="creative_intelligence",
        display_name="Creative Intelligence",
        description="Generates brand-consistent ad copy, headlines, poster concepts, and platform variants.",
        tools=["brand_profile_reader", "copy_generator", "poster_concept_generator"],
        permissions=["read:brand_identity", "write:creatives"],
    ),
    AgentDefinition(
        name="campaign_execution",
        display_name="Campaign Execution",
        description="Prepares and executes campaigns via provider-independent adapters (Meta, Mock).",
        tools=["ad_account_reader", "campaign_builder", "creative_uploader"],
        permissions=["read:campaigns", "propose:campaign_mutations"],
    ),
    AgentDefinition(
        name="analytics",
        display_name="Analytics",
        description="Collects and normalizes ROAS, CAC, CTR, CPC, CPA, and separates platform vs verified revenue.",
        tools=["metrics_aggregator", "kpi_calculator", "attribution_reader"],
        permissions=["read:metrics", "write:analytics_reports"],
    ),
    AgentDefinition(
        name="optimization",
        display_name="Optimization",
        description="Analyzes performance with statistical thresholds and proposes justified budget/creative actions.",
        tools=["fatigue_detector", "anomaly_detector", "budget_optimizer"],
        permissions=["read:analytics", "propose:optimizations"],
    ),
    AgentDefinition(
        name="safety_governance",
        display_name="Safety & Governance",
        description="Deterministic guardrail validating budgets, objectives, permissions, and emergency stop.",
        tools=["budget_validator", "policy_checker", "audit_logger"],
        permissions=["enforce:safety_gates", "block:unsafe_actions"],
    ),
    AgentDefinition(
        name="marketing_memory",
        display_name="Marketing Memory",
        description="Stores and retrieves historical campaigns, experiments, and outcomes for continuous learning.",
        tools=["memory_search", "memory_writer"],
        permissions=["read:memory", "write:memory"],
    ),
]

AGENT_MAP = {a.name: a for a in AGENT_REGISTRY}
