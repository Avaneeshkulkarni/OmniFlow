from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.models.agents import AgentConfig, AgentMemory, AgentMessage, AgentTask
from app.models.business import BrandIdentityProfile, BudgetConstraint, BusinessProfile
from app.models.marketing import AgentRun, ApprovalRequest
from app.services.creative_studio import generate_ai_poster_concepts
from app.services.governance import evaluate_campaign_action, record_audit_log
from app.services.growth import analyze_and_propose_optimizations, compute_analytics_breakdown
from app.services.intelligence import generate_intelligence_report, generate_marketing_strategy


class OrchestratorState(TypedDict):
    objective: str
    intent: str
    proposed_daily_budget: float
    campaign_objective: str
    memory_context: list[dict[str, Any]]
    brand_context: dict[str, Any]
    agent_outputs: dict[str, Any]
    governance_decision: str
    governance_reason: str
    final_status: str


def classify_intent(objective: str) -> str:
    """Classify user command into a focused multi-agent workflow intent."""
    text = objective.lower()
    has_campaign = any(k in text for k in ("campaign", "launch ad", "meta ads", "run ads", "budget"))
    has_creative = any(k in text for k in ("poster", "creative", "ad copy", "diwali", "banner", "caption"))
    has_strategy = any(k in text for k in ("strategy", "plan", "funnel", "calendar", "roadmap"))
    has_intel = any(k in text for k in ("research", "market", "competitor", "swot", "persona", "audience"))
    has_analytics = any(k in text for k in ("analytics", "roas", "ctr", "cpc", "cpa", "performance", "drop", "metrics"))
    has_opt = any(k in text for k in ("optimize", "scale", "fatigue", "reduce cost", "underperforming"))
    has_memory = any(k in text for k in ("previous", "history", "what worked", "memory", "past"))

    if has_opt:
        return "optimization_review"
    if has_analytics:
        return "analytics_reporting"
    if has_memory:
        return "memory_query"
    if has_campaign and (has_creative or has_strategy):
        return "full_autonomous_pipeline"
    if has_campaign:
        return "campaign_launch"
    if has_creative:
        return "creative_generation"
    if has_strategy:
        return "strategy_planning"
    if has_intel:
        return "intelligence_research"
    return "full_autonomous_pipeline"


async def run_orchestrator_workflow(
    db: Session,
    *,
    business: BusinessProfile,
    user_id: str,
    objective: str,
    proposed_daily_budget: float = 1000.0,
    campaign_objective: str = "sales",
) -> AgentRun:
    """Execute the intent-routed LangGraph Central Orchestrator workflow."""
    intent = classify_intent(objective)
    run = AgentRun(
        organization_id=business.organization_id,
        business_id=business.id,
        agent_name="central_orchestrator",
        objective=objective,
        status="running",
        input_payload={
            "objective": objective,
            "intent": intent,
            "proposed_daily_budget": proposed_daily_budget,
            "campaign_objective": campaign_objective,
        },
    )
    db.add(run)
    db.flush()

    disabled_agents = {
        c.agent_name
        for c in db.query(AgentConfig)
        .filter(AgentConfig.business_id == business.id, AgentConfig.is_enabled.is_(False))
        .all()
    }
    brand = (
        db.query(BrandIdentityProfile)
        .filter(BrandIdentityProfile.business_id == business.id)
        .first()
    )
    constraints = (
        db.query(BudgetConstraint)
        .filter(BudgetConstraint.business_id == business.id)
        .first()
    )
    memories = (
        db.query(AgentMemory)
        .filter(AgentMemory.business_id == business.id)
        .order_by(AgentMemory.created_at.desc())
        .limit(5)
        .all()
    )

    step_counter = {"n": 0}

    def _log_msg(sender: str, recipient: str, payload: dict[str, Any]) -> None:
        db.add(
            AgentMessage(
                organization_id=business.organization_id,
                business_id=business.id,
                agent_run_id=run.id,
                sender_agent=sender,
                recipient_agent=recipient,
                payload=payload,
            )
        )

    def _add_task(agent_name: str, desc: str, status: str, out: dict[str, Any]) -> None:
        step_counter["n"] += 1
        db.add(
            AgentTask(
                organization_id=business.organization_id,
                business_id=business.id,
                agent_run_id=run.id,
                agent_name=agent_name,
                step_order=step_counter["n"],
                description=desc,
                status=status,
                output_data=out,
            )
        )

    async def observe_memory_node(state: OrchestratorState) -> dict[str, Any]:
        mem_list = [
            {"title": m.title, "outcome": m.outcome_status, "type": m.memory_type}
            for m in memories
        ]
        brand_ctx = (
            {
                "company_name": brand.company_name,
                "brand_tone": brand.brand_tone,
                "products": brand.products,
            }
            if brand
            else {"company_name": business.name, "industry": business.industry}
        )
        _add_task(
            "marketing_memory",
            f"Retrieve memory context for intent '{state['intent']}'",
            "completed",
            {"memories_found": len(mem_list), "brand": brand_ctx},
        )
        _log_msg("central_orchestrator", "marketing_memory", {"intent": state["intent"]})
        return {"memory_context": mem_list, "brand_context": brand_ctx, "agent_outputs": {}}

    async def intelligence_node(state: OrchestratorState) -> dict[str, Any]:
        outputs = dict(state.get("agent_outputs", {}))
        if "marketing_intelligence" in disabled_agents:
            _add_task("marketing_intelligence", "Skipped (disabled)", "skipped", {})
            return {"agent_outputs": outputs}
        rep = await generate_intelligence_report(
            db, business=business, user_id=user_id, focus_area=state["objective"][:120]
        )
        outputs["intelligence_summary"] = rep.market_summary
        outputs["intelligence_report_id"] = rep.id
        _add_task(
            "marketing_intelligence",
            "Executed market & audience intelligence tool",
            "completed",
            {"report_id": rep.id, "opportunity_score": rep.opportunity_score},
        )
        return {"agent_outputs": outputs}

    async def strategy_node(state: OrchestratorState) -> dict[str, Any]:
        outputs = dict(state.get("agent_outputs", {}))
        if "marketing_strategy" in disabled_agents:
            _add_task("marketing_strategy", "Skipped (disabled)", "skipped", {})
            return {"agent_outputs": outputs}
        strat = await generate_marketing_strategy(
            db,
            business=business,
            user_id=user_id,
            objective=state["campaign_objective"],
            monthly_budget=state["proposed_daily_budget"] * 30,
            target_audience_summary=state["objective"][:200],
        )
        outputs["strategy_summary"] = f"{strat.title} (Monthly: {strat.monthly_budget})"
        outputs["strategy_id"] = strat.id
        _add_task(
            "marketing_strategy",
            "Executed channel & budget strategy tool",
            "completed",
            {"strategy_id": strat.id, "monthly_budget": strat.monthly_budget},
        )
        return {"agent_outputs": outputs}

    async def creative_node(state: OrchestratorState) -> dict[str, Any]:
        outputs = dict(state.get("agent_outputs", {}))
        if "creative_intelligence" in disabled_agents:
            _add_task("creative_intelligence", "Skipped (disabled)", "skipped", {})
            return {"agent_outputs": outputs}
        job = await generate_ai_poster_concepts(
            db,
            business=business,
            prompt=state["objective"],
            occasion=None,
            offer=None,
            language="en",
            design_style="modern",
            width=1080,
            height=1080,
        )
        outputs["creative_summary"] = f"Generated {len(job.concepts_json)} editable creative concepts."
        outputs["creative_job_id"] = job.id
        _add_task(
            "creative_intelligence",
            "Generated 3 editable creative concepts",
            "completed",
            {"job_id": job.id, "concepts": len(job.concepts_json)},
        )
        return {"agent_outputs": outputs}

    async def analytics_node(state: OrchestratorState) -> dict[str, Any]:
        outputs = dict(state.get("agent_outputs", {}))
        breakdown = compute_analytics_breakdown(db, business)
        outputs["analytics_summary"] = f"Analyzed {len(breakdown['channels'])} channel(s)."
        outputs["analytics"] = breakdown
        _add_task(
            "analytics",
            "Aggregated channel KPIs and attribution",
            "completed",
            {"channels": len(breakdown["channels"])},
        )
        return {"agent_outputs": outputs}

    async def optimization_node(state: OrchestratorState) -> dict[str, Any]:
        outputs = dict(state.get("agent_outputs", {}))
        recs = analyze_and_propose_optimizations(db, business=business, user_id=user_id)
        outputs["optimization_summary"] = recs[0].title if recs else "No optimizations needed."
        _add_task(
            "optimization",
            "Evaluated performance thresholds and generated optimization proposal",
            "completed",
            {"recommendations": len(recs)},
        )
        return {"agent_outputs": outputs}

    async def safety_gate_node(state: OrchestratorState) -> dict[str, Any]:
        if state["intent"] in (
            "intelligence_research",
            "strategy_planning",
            "creative_generation",
            "analytics_reporting",
            "memory_query",
        ):
            _add_task(
                "safety_governance",
                "Read/planning intent verified (no external ad spend mutation)",
                "completed",
                {"decision": "allow"},
            )
            return {
                "governance_decision": "allow",
                "governance_reason": "Non-spending planning/analysis action.",
            }

        decision = evaluate_campaign_action(
            business,
            constraints,
            daily_budget=state["proposed_daily_budget"],
            objective=state["campaign_objective"],
        )
        _add_task(
            "safety_governance",
            "Validate budgets, allowed objectives, autonomy mode, and emergency stop",
            "completed" if decision.decision != "block" else "blocked",
            {"decision": decision.decision, "reason": decision.reason},
        )
        _log_msg(
            "safety_governance",
            "central_orchestrator",
            {"decision": decision.decision, "reason": decision.reason},
        )
        return {
            "governance_decision": decision.decision,
            "governance_reason": decision.reason,
        }

    def route_after_memory(state: OrchestratorState) -> str:
        return state["intent"]

    def route_after_safety(state: OrchestratorState) -> str:
        return state["governance_decision"]

    async def approval_node(state: OrchestratorState) -> dict[str, Any]:
        approval = ApprovalRequest(
            organization_id=business.organization_id,
            business_id=business.id,
            agent_run_id=run.id,
            action_type="campaign.launch_proposal",
            summary=f"Proposed {state['campaign_objective']} workflow: {state['objective'][:140]}",
            proposed_payload={
                "daily_budget": state["proposed_daily_budget"],
                "campaign_objective": state["campaign_objective"],
                **state.get("agent_outputs", {}),
            },
            estimated_spend=state["proposed_daily_budget"],
            status="pending",
        )
        db.add(approval)
        return {"final_status": "awaiting_approval"}

    async def blocked_node(state: OrchestratorState) -> dict[str, Any]:
        return {"final_status": "blocked"}

    async def allow_node(state: OrchestratorState) -> dict[str, Any]:
        return {"final_status": "completed"}

    graph = StateGraph(OrchestratorState)
    graph.add_node("observe_memory", observe_memory_node)
    graph.add_node("intelligence", intelligence_node)
    graph.add_node("strategy", strategy_node)
    graph.add_node("creative", creative_node)
    graph.add_node("analytics", analytics_node)
    graph.add_node("optimization", optimization_node)
    graph.add_node("safety_gate", safety_gate_node)
    graph.add_node("require_approval", approval_node)
    graph.add_node("block", blocked_node)
    graph.add_node("allow", allow_node)

    graph.add_edge(START, "observe_memory")
    graph.add_conditional_edges(
        "observe_memory",
        route_after_memory,
        {
            "intelligence_research": "intelligence",
            "strategy_planning": "strategy",
            "creative_generation": "creative",
            "analytics_reporting": "analytics",
            "optimization_review": "optimization",
            "memory_query": "safety_gate",
            "campaign_launch": "safety_gate",
            "full_autonomous_pipeline": "intelligence",
        },
    )
    def route_after_intelligence(state: OrchestratorState) -> str:
        return "safety_gate" if state["intent"] == "intelligence_research" else "strategy"

    def route_after_strategy(state: OrchestratorState) -> str:
        return "safety_gate" if state["intent"] == "strategy_planning" else "creative"

    graph.add_conditional_edges(
        "intelligence",
        route_after_intelligence,
        {"safety_gate": "safety_gate", "strategy": "strategy"},
    )
    graph.add_conditional_edges(
        "strategy",
        route_after_strategy,
        {"safety_gate": "safety_gate", "creative": "creative"},
    )
    graph.add_edge("creative", "safety_gate")
    graph.add_edge("analytics", "safety_gate")
    graph.add_edge("optimization", "safety_gate")

    graph.add_conditional_edges(
        "safety_gate",
        route_after_safety,
        {
            "require_approval": "require_approval",
            "block": "block",
            "allow": "allow",
        },
    )
    graph.add_edge("require_approval", END)
    graph.add_edge("block", END)
    graph.add_edge("allow", END)

    compiled = graph.compile()
    final_state = await compiled.ainvoke(
        {
            "objective": objective,
            "intent": intent,
            "proposed_daily_budget": proposed_daily_budget,
            "campaign_objective": campaign_objective,
            "memory_context": [],
            "brand_context": {},
            "agent_outputs": {},
            "governance_decision": "",
            "governance_reason": "",
            "final_status": "running",
        }
    )

    run.status = final_state["final_status"]
    run.output_payload = {
        "intent": intent,
        "governance_decision": final_state["governance_decision"],
        "governance_reason": final_state["governance_reason"],
        **final_state.get("agent_outputs", {}),
    }
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="agent",
        actor_id="central_orchestrator",
        action=f"orchestrator.run.{run.status}",
        resource_type="agent_run",
        resource_id=run.id,
        details={
            "triggered_by_user": user_id,
            "intent": intent,
            "governance_decision": final_state["governance_decision"],
        },
    )
    db.commit()
    db.refresh(run)
    return run
