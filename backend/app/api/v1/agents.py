from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents.orchestrator import run_orchestrator_workflow
from app.agents.registry import AGENT_MAP, AGENT_REGISTRY
from app.api.deps import get_scoped_business, require_roles
from app.db.base import utc_now
from app.db.session import get_db
from app.models.agents import AgentConfig, AgentMemory, AgentTask
from app.models.business import BusinessProfile
from app.models.marketing import AgentRun, ApprovalRequest, Campaign
from app.models.user import OrganizationMember, OrganizationRole
from app.schemas.agents import (
    AgentConfigUpdate,
    AgentRunRead,
    AgentStatusRead,
    AgentTaskRead,
    ApprovalDecisionRequest,
    ApprovalRequestRead,
    CommandRequest,
    MemoryCreate,
    MemoryRead,
)
from app.services.governance import record_audit_log

router = APIRouter(prefix="/businesses/{business_id}", tags=["agents"])


@router.get("/agents", response_model=list[AgentStatusRead])
def list_agents(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[AgentStatusRead]:
    configs = {
        c.agent_name: c
        for c in db.query(AgentConfig).filter(AgentConfig.business_id == business.id).all()
    }
    tasks = db.query(AgentTask).filter(AgentTask.business_id == business.id).all()

    results: list[AgentStatusRead] = []
    for agent_def in AGENT_REGISTRY:
        agent_tasks = [t for t in tasks if t.agent_name == agent_def.name]
        success_count = sum(1 for t in agent_tasks if t.status == "completed")
        fail_count = sum(1 for t in agent_tasks if t.status in ("failed", "blocked"))
        last_exec = max((t.created_at for t in agent_tasks), default=None)
        cfg = configs.get(agent_def.name)
        results.append(
            AgentStatusRead(
                name=agent_def.name,
                display_name=agent_def.display_name,
                description=agent_def.description,
                tools=agent_def.tools,
                permissions=agent_def.permissions,
                is_enabled=cfg.is_enabled if cfg else True,
                successful_runs=success_count,
                failed_runs=fail_count,
                last_execution=last_exec,
            )
        )
    return results


@router.patch("/agents/{agent_name}", response_model=AgentStatusRead)
def update_agent_config(
    agent_name: str,
    payload: AgentConfigUpdate,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> AgentStatusRead:
    if agent_name not in AGENT_MAP:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown agent")

    cfg = (
        db.query(AgentConfig)
        .filter(AgentConfig.business_id == business.id, AgentConfig.agent_name == agent_name)
        .first()
    )
    if cfg:
        cfg.is_enabled = payload.is_enabled
        cfg.settings_json = payload.settings_json
    else:
        cfg = AgentConfig(
            organization_id=business.organization_id,
            business_id=business.id,
            agent_name=agent_name,
            is_enabled=payload.is_enabled,
            settings_json=payload.settings_json,
        )
        db.add(cfg)

    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="agent.config_updated",
        resource_type="agent_config",
        resource_id=agent_name,
        details={"is_enabled": payload.is_enabled},
    )
    db.commit()

    agent_def = AGENT_MAP[agent_name]
    return AgentStatusRead(
        name=agent_def.name,
        display_name=agent_def.display_name,
        description=agent_def.description,
        tools=agent_def.tools,
        permissions=agent_def.permissions,
        is_enabled=cfg.is_enabled,
        successful_runs=0,
        failed_runs=0,
        last_execution=None,
    )


@router.post("/command", response_model=AgentRunRead, status_code=status.HTTP_201_CREATED)
async def execute_command(
    payload: CommandRequest,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> AgentRunRead:
    run = await run_orchestrator_workflow(
        db,
        business=business,
        user_id=membership.user_id,
        objective=payload.objective,
        proposed_daily_budget=payload.proposed_daily_budget,
        campaign_objective=payload.campaign_objective,
    )
    tasks = (
        db.query(AgentTask)
        .filter(AgentTask.agent_run_id == run.id)
        .order_by(AgentTask.step_order.asc())
        .all()
    )
    return AgentRunRead(
        id=run.id,
        agent_name=run.agent_name,
        objective=run.objective,
        status=run.status,
        input_payload=run.input_payload,
        output_payload=run.output_payload,
        created_at=run.created_at,
        tasks=[AgentTaskRead.model_validate(t) for t in tasks],
    )


@router.get("/agent-runs", response_model=list[AgentRunRead])
def list_agent_runs(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[AgentRunRead]:
    runs = (
        db.query(AgentRun)
        .filter(AgentRun.business_id == business.id)
        .order_by(AgentRun.created_at.desc())
        .limit(20)
        .all()
    )
    output: list[AgentRunRead] = []
    for run in runs:
        tasks = (
            db.query(AgentTask)
            .filter(AgentTask.agent_run_id == run.id)
            .order_by(AgentTask.step_order.asc())
            .all()
        )
        output.append(
            AgentRunRead(
                id=run.id,
                agent_name=run.agent_name,
                objective=run.objective,
                status=run.status,
                input_payload=run.input_payload,
                output_payload=run.output_payload,
                created_at=run.created_at,
                tasks=[AgentTaskRead.model_validate(t) for t in tasks],
            )
        )
    return output


@router.get("/approvals", response_model=list[ApprovalRequestRead])
def list_approvals(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[ApprovalRequest]:
    return (
        db.query(ApprovalRequest)
        .filter(ApprovalRequest.business_id == business.id)
        .order_by(ApprovalRequest.created_at.desc())
        .all()
    )


@router.post("/approvals/{approval_id}/decide", response_model=ApprovalRequestRead)
def decide_approval(
    approval_id: str,
    payload: ApprovalDecisionRequest,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> ApprovalRequest:
    req = (
        db.query(ApprovalRequest)
        .filter(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.business_id == business.id,
        )
        .first()
    )
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval request not found")
    if req.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Approval request already decided"
        )

    req.status = payload.decision
    req.decided_by_user_id = membership.user_id
    req.decided_at = utc_now()

    if req.agent_run_id:
        run = db.query(AgentRun).filter(AgentRun.id == req.agent_run_id).first()
        if run:
            run.status = "approved" if payload.decision == "approved" else "rejected"

    if payload.decision == "approved" and req.action_type in (
        "campaign.create",
        "campaign.launch_proposal",
    ):
        proposed = req.proposed_payload or {}
        db.add(
            Campaign(
                organization_id=business.organization_id,
                business_id=business.id,
                provider=str(proposed.get("provider", "meta")),
                name=str(proposed.get("name", req.summary[:80])),
                objective=str(proposed.get("campaign_objective", proposed.get("objective", "sales"))),
                daily_budget=float(proposed.get("daily_budget", req.estimated_spend or 500.0)),
                status="active",
                is_simulated=True,
            )
        )

    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action=f"approval.{payload.decision}",
        resource_type="approval_request",
        resource_id=req.id,
        details={"estimated_spend": req.estimated_spend},
    )
    db.commit()
    db.refresh(req)
    return req


@router.get("/memory", response_model=list[MemoryRead])
def list_memories(
    q: str | None = Query(default=None),
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[AgentMemory]:
    query = db.query(AgentMemory).filter(AgentMemory.business_id == business.id)
    if q:
        like = f"%{q}%"
        query = query.filter(
            (AgentMemory.title.ilike(like)) | (AgentMemory.content.ilike(like))
        )
    return query.order_by(AgentMemory.created_at.desc()).limit(50).all()


@router.post("/memory", response_model=MemoryRead, status_code=status.HTTP_201_CREATED)
def create_memory(
    payload: MemoryCreate,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> AgentMemory:
    mem = AgentMemory(
        organization_id=business.organization_id,
        business_id=business.id,
        **payload.model_dump(),
    )
    db.add(mem)
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="memory.created",
        resource_type="agent_memory",
        resource_id="pending",
        details={"title": payload.title, "type": payload.memory_type},
    )
    db.commit()
    db.refresh(mem)
    return mem
