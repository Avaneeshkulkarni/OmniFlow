from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.models.agents import AgentMemory, AgentMessage, AgentTask
from app.models.business import BrandIdentityProfile, BudgetConstraint, BusinessProfile
from app.models.marketing import AgentRun, ApprovalRequest
from app.providers.llm import get_llm_provider
from app.services.governance import evaluate_campaign_action, record_audit_log


class OrchestratorState(TypedDict):
    objective: str
    proposed_daily_budget: float
    campaign_objective: str
    memory_context: list[dict[str, Any]]
    brand_context: dict[str, Any]
    plan_steps: list[dict[str, Any]]
    intelligence_summary: str
    strategy_summary: str
    creative_summary: str
    governance_decision: str
    governance_reason: str
    final_status: str


async def run_orchestrator_workflow(
    db: Session,
    *,
    business: BusinessProfile,
    user_id: str,
    objective: str,
    proposed_daily_budget: float = 1000.0,
    campaign_objective: str = "sales",
) -> AgentRun:
    """Execute the LangGraph Central Orchestrator workflow and persist full execution state."""
    run = AgentRun(
        organization_id=business.organization_id,
        business_id=business.id,
        agent_name="central_orchestrator",
        objective=objective,
        status="running",
        input_payload={
            "objective": objective,
            "proposed_daily_budget": proposed_daily_budget,
            "campaign_objective": campaign_objective,
        },
    )
    db.add(run)
    db.flush()

    llm = get_llm_provider()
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

    def _add_task(agent_name: str, step_order: int, desc: str, status: str, out: dict[str, Any]) -> None:
        db.add(
            AgentTask(
                organization_id=business.organization_id,
                business_id=business.id,
                agent_run_id=run.id,
                agent_name=agent_name,
                step_order=step_order,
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
            1,
            "Retrieve historical marketing memory and brand identity",
            "completed",
            {"memories_found": len(mem_list), "brand": brand_ctx},
        )
        _log_msg("central_orchestrator", "marketing_memory", {"action": "retrieve_context"})
        return {"memory_context": mem_list, "brand_context": brand_ctx}

    async def intelligence_strategy_creative_node(state: OrchestratorState) -> dict[str, Any]:
        intel_res = await llm.generate(
            f"Analyze market & audience for {business.name} ({business.industry}). Objective: {state['objective']}"
        )
        strat_res = await llm.generate(
            f"Create channel & budget plan (daily {state['proposed_daily_budget']} {business.currency}) for {state['objective']}"
        )
        creat_res = await llm.generate(
            f"Draft brand-consistent ad copy for {state['brand_context'].get('company_name', business.name)}"
        )

        _add_task(
            "marketing_intelligence",
            2,
            "Analyze business market and audience segments",
            "completed",
            {"summary": intel_res.content, "is_simulated": intel_res.is_simulated},
        )
        _add_task(
            "marketing_strategy",
            3,
            "Generate structured channel and budget strategy",
            "completed",
            {"summary": strat_res.content, "is_simulated": strat_res.is_simulated},
        )
        _add_task(
            "creative_intelligence",
            4,
            "Generate brand-compliant creative concepts and copy",
            "completed",
            {"summary": creat_res.content, "is_simulated": creat_res.is_simulated},
        )
        _log_msg(
            "central_orchestrator",
            "campaign_execution",
            {"objective": state["campaign_objective"], "daily_budget": state["proposed_daily_budget"]},
        )
        return {
            "intelligence_summary": intel_res.content,
            "strategy_summary": strat_res.content,
            "creative_summary": creat_res.content,
            "plan_steps": [
                {"agent": "marketing_memory", "status": "completed"},
                {"agent": "marketing_intelligence", "status": "completed"},
                {"agent": "marketing_strategy", "status": "completed"},
                {"agent": "creative_intelligence", "status": "completed"},
            ],
        }

    async def safety_gate_node(state: OrchestratorState) -> dict[str, Any]:
        decision = evaluate_campaign_action(
            business,
            constraints,
            daily_budget=state["proposed_daily_budget"],
            objective=state["campaign_objective"],
        )
        _add_task(
            "safety_governance",
            5,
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
                "strategy_summary": state["strategy_summary"],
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
    graph.add_node("plan_and_create", intelligence_strategy_creative_node)
    graph.add_node("safety_gate", safety_gate_node)
    graph.add_node("require_approval", approval_node)
    graph.add_node("block", blocked_node)
    graph.add_node("allow", allow_node)

    graph.add_edge(START, "observe_memory")
    graph.add_edge("observe_memory", "plan_and_create")
    graph.add_edge("plan_and_create", "safety_gate")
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
            "proposed_daily_budget": proposed_daily_budget,
            "campaign_objective": campaign_objective,
            "memory_context": [],
            "brand_context": {},
            "plan_steps": [],
            "intelligence_summary": "",
            "strategy_summary": "",
            "creative_summary": "",
            "governance_decision": "",
            "governance_reason": "",
            "final_status": "running",
        }
    )

    run.status = final_state["final_status"]
    run.output_payload = {
        "governance_decision": final_state["governance_decision"],
        "governance_reason": final_state["governance_reason"],
        "intelligence_summary": final_state["intelligence_summary"],
        "strategy_summary": final_state["strategy_summary"],
        "creative_summary": final_state["creative_summary"],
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
            "governance_decision": final_state["governance_decision"],
        },
    )
    db.commit()
    db.refresh(run)
    return run
