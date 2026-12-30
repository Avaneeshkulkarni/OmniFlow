from datetime import date
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.api.deps import get_scoped_business, require_roles
from app.core.config import get_settings
from app.core.security import decrypt_secret, encrypt_secret
from app.db.session import get_db
from app.models.business import BudgetConstraint, BusinessProfile
from app.models.marketing import (
    ApprovalRequest,
    Campaign,
    ConnectedAccount,
    IntegrationCredential,
    MarketingMetric,
)
from app.models.user import OrganizationMember, OrganizationRole
from app.providers.advertising import get_advertising_provider
from app.schemas.campaigns import (
    CampaignCreateRequest,
    CampaignRead,
    ConnectedAccountRead,
    MetaOAuthStatus,
)
from app.services.governance import evaluate_campaign_action, record_audit_log
from app.services.idempotency import get_idempotent_response, save_idempotent_response

router = APIRouter(prefix="/businesses/{business_id}", tags=["campaigns"])
meta_oauth_router = APIRouter(prefix="/integrations/meta", tags=["integrations"])


def _resolve_provider_and_token(
    db: Session, business_id: str, provider_name: str, is_demo_hint: bool | None = None
):
    account = (
        db.query(ConnectedAccount)
        .filter(
            ConnectedAccount.business_id == business_id,
            ConnectedAccount.provider == provider_name,
        )
        .order_by(ConnectedAccount.is_demo.asc(), ConnectedAccount.created_at.desc())
        .first()
    )
    is_demo = is_demo_hint if is_demo_hint is not None else (account.is_demo if account else True)
    token = "demo_token"
    if account:
        cred = (
            db.query(IntegrationCredential)
            .filter(IntegrationCredential.connected_account_id == account.id)
            .first()
        )
        if cred:
            token = decrypt_secret(cred.encrypted_access_token)
    return get_advertising_provider(is_demo=is_demo), token, account, is_demo


@meta_oauth_router.get("/callback")
async def meta_oauth_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: Session = Depends(get_db),
):
    """Exchange Meta OAuth authorization code for an access token and store encrypted credentials."""
    settings = get_settings()
    if not settings.META_APP_ID or not settings.META_APP_SECRET:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Meta App credentials are not configured.",
        )
    business = db.query(BusinessProfile).filter(BusinessProfile.id == state).first()
    if not business:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Business not found")

    async with httpx.AsyncClient(timeout=20.0) as client:
        token_resp = await client.get(
            "https://graph.facebook.com/v21.0/oauth/access_token",
            params={
                "client_id": settings.META_APP_ID,
                "redirect_uri": settings.META_REDIRECT_URI,
                "client_secret": settings.META_APP_SECRET,
                "code": code,
            },
        )
        if token_resp.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Meta token exchange failed: {token_resp.text}",
            )
        access_token = token_resp.json().get("access_token")
        if not access_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Meta did not return an access_token",
            )

    provider = get_advertising_provider(is_demo=False)
    accounts = await provider.get_accounts(access_token)
    first_acc = accounts[0] if accounts else {"id": "act_meta_default", "name": f"{business.name} Meta Ads"}

    connected = ConnectedAccount(
        organization_id=business.organization_id,
        business_id=business.id,
        provider="meta",
        account_type="ad_account",
        external_account_id=first_acc["id"],
        account_name=first_acc.get("name", "Meta Ad Account"),
        is_demo=False,
        status="connected",
    )
    db.add(connected)
    db.flush()

    db.add(
        IntegrationCredential(
            organization_id=business.organization_id,
            connected_account_id=connected.id,
            encrypted_access_token=encrypt_secret(access_token),
            scopes=["ads_management", "ads_read", "business_management"],
        )
    )
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id="meta_oauth",
        action="integration.meta_connected",
        resource_type="connected_account",
        resource_id=connected.id,
        details={"external_account_id": connected.external_account_id},
    )
    db.commit()
    return RedirectResponse(url="http://localhost:5173/integrations?meta=connected")


@router.get("/integrations", response_model=list[ConnectedAccountRead])
def list_integrations(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[ConnectedAccount]:
    return (
        db.query(ConnectedAccount)
        .filter(ConnectedAccount.business_id == business.id)
        .order_by(ConnectedAccount.created_at.desc())
        .all()
    )


@router.get("/integrations/meta/oauth-url", response_model=MetaOAuthStatus)
def get_meta_oauth_url(
    business: BusinessProfile = Depends(get_scoped_business),
) -> MetaOAuthStatus:
    settings = get_settings()
    if not settings.META_APP_ID or not settings.META_APP_SECRET:
        return MetaOAuthStatus(
            configured=False,
            oauth_url=None,
            required_env_vars=["META_APP_ID", "META_APP_SECRET", "META_REDIRECT_URI"],
        )
    params = urlencode(
        {
            "client_id": settings.META_APP_ID,
            "redirect_uri": settings.META_REDIRECT_URI,
            "scope": "ads_management,ads_read,business_management",
            "state": business.id,
        }
    )
    return MetaOAuthStatus(
        configured=True,
        oauth_url=f"https://www.facebook.com/v21.0/dialog/oauth?{params}",
        required_env_vars=[],
    )


@router.post("/integrations/connect-demo", response_model=ConnectedAccountRead, status_code=status.HTTP_201_CREATED)
def connect_demo_meta_account(
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> ConnectedAccount:
    existing = (
        db.query(ConnectedAccount)
        .filter(
            ConnectedAccount.business_id == business.id,
            ConnectedAccount.provider == "meta",
            ConnectedAccount.is_demo.is_(True),
        )
        .first()
    )
    if existing:
        return existing

    account = ConnectedAccount(
        organization_id=business.organization_id,
        business_id=business.id,
        provider="meta",
        account_type="ad_account",
        external_account_id="act_demo_001",
        account_name=f"{business.name} Demo Meta Ad Account",
        is_demo=True,
        status="connected",
    )
    db.add(account)
    db.flush()

    db.add(
        IntegrationCredential(
            organization_id=business.organization_id,
            connected_account_id=account.id,
            encrypted_access_token=encrypt_secret("demo_meta_access_token"),
            scopes=["ads_management", "ads_read"],
        )
    )
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="integration.demo_connected",
        resource_type="connected_account",
        resource_id=account.id,
    )
    db.commit()
    db.refresh(account)
    return account


@router.get("/campaigns", response_model=list[CampaignRead])
def list_campaigns(
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> list[Campaign]:
    return (
        db.query(Campaign)
        .filter(Campaign.business_id == business.id)
        .order_by(Campaign.created_at.desc())
        .all()
    )


@router.post("/campaigns", response_model=CampaignRead, status_code=status.HTTP_201_CREATED)
async def create_campaign(
    payload: CampaignCreateRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> Campaign | JSONResponse:
    existing_idem = get_idempotent_response(
        db, business_id=business.id, endpoint="POST:/campaigns", key=idempotency_key
    )
    if existing_idem:
        return JSONResponse(
            status_code=existing_idem.response_status, content=existing_idem.response_body
        )
    constraints = (
        db.query(BudgetConstraint).filter(BudgetConstraint.business_id == business.id).first()
    )
    decision = evaluate_campaign_action(
        business,
        constraints,
        daily_budget=payload.daily_budget,
        objective=payload.objective,
    )
    if decision.decision == "block":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=decision.reason)

    account = (
        db.query(ConnectedAccount)
        .filter(ConnectedAccount.business_id == business.id, ConnectedAccount.provider == payload.provider)
        .first()
    )
    is_demo = account.is_demo if account else True

    if decision.decision == "require_approval":
        campaign = Campaign(
            organization_id=business.organization_id,
            business_id=business.id,
            provider=payload.provider,
            name=payload.name,
            objective=payload.objective,
            daily_budget=payload.daily_budget,
            status="pending_approval",
            is_simulated=is_demo,
        )
        db.add(campaign)
        db.flush()
        db.add(
            ApprovalRequest(
                organization_id=business.organization_id,
                business_id=business.id,
                action_type="campaign.create",
                summary=f"Create {payload.provider} campaign '{payload.name}' ({payload.daily_budget}/day)",
                proposed_payload=payload.model_dump(),
                estimated_spend=payload.daily_budget,
                status="pending",
            )
        )
    else:
        token = "demo_token"
        if account:
            cred = (
                db.query(IntegrationCredential)
                .filter(IntegrationCredential.connected_account_id == account.id)
                .first()
            )
            if cred:
                token = decrypt_secret(cred.encrypted_access_token)
        provider = get_advertising_provider(is_demo=is_demo)
        ext = await provider.create_campaign(
            token,
            account.external_account_id if account else "act_demo_001",
            payload.model_dump(),
        )
        campaign = Campaign(
            organization_id=business.organization_id,
            business_id=business.id,
            provider=payload.provider,
            external_campaign_id=ext["external_campaign_id"],
            name=payload.name,
            objective=payload.objective,
            daily_budget=payload.daily_budget,
            status=ext["status"],
            is_simulated=ext["is_simulated"],
        )
        db.add(campaign)

    db.flush()
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="campaign.created",
        resource_type="campaign",
        resource_id=campaign.id,
        details={"governance_decision": decision.decision, "is_simulated": campaign.is_simulated},
    )
    db.commit()
    db.refresh(campaign)
    save_idempotent_response(
        db,
        business_id=business.id,
        endpoint="POST:/campaigns",
        key=idempotency_key,
        status_code=201,
        body=CampaignRead.model_validate(campaign).model_dump(mode="json"),
    )
    return campaign


@router.post("/campaigns/{campaign_id}/pause", response_model=CampaignRead)
async def pause_campaign(
    campaign_id: str,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> Campaign:
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.business_id == business.id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    provider, token, _acc, _is_demo = _resolve_provider_and_token(
        db, business.id, campaign.provider, is_demo_hint=campaign.is_simulated
    )
    await provider.pause_campaign(token, campaign.external_campaign_id or campaign.id)
    campaign.status = "paused"
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="campaign.paused",
        resource_type="campaign",
        resource_id=campaign.id,
    )
    db.commit()
    db.refresh(campaign)
    return campaign


@router.post("/campaigns/{campaign_id}/resume", response_model=CampaignRead)
async def resume_campaign(
    campaign_id: str,
    business: BusinessProfile = Depends(get_scoped_business),
    membership: OrganizationMember = Depends(
        require_roles([OrganizationRole.OWNER.value, OrganizationRole.MARKETING_MANAGER.value])
    ),
    db: Session = Depends(get_db),
) -> Campaign:
    if business.emergency_stop:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Emergency stop is active; cannot resume campaigns.",
        )
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.business_id == business.id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    provider, token, _acc, _is_demo = _resolve_provider_and_token(
        db, business.id, campaign.provider, is_demo_hint=campaign.is_simulated
    )
    await provider.resume_campaign(token, campaign.external_campaign_id or campaign.id)
    campaign.status = "active"
    record_audit_log(
        db,
        organization_id=business.organization_id,
        business_id=business.id,
        actor_type="user",
        actor_id=membership.user_id,
        action="campaign.resumed",
        resource_type="campaign",
        resource_id=campaign.id,
    )
    db.commit()
    db.refresh(campaign)
    return campaign


@router.post("/campaigns/{campaign_id}/sync-insights")
async def sync_campaign_insights(
    campaign_id: str,
    business: BusinessProfile = Depends(get_scoped_business),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.business_id == business.id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Campaign not found")

    provider, token, _acc, _is_demo = _resolve_provider_and_token(
        db, business.id, campaign.provider, is_demo_hint=campaign.is_simulated
    )
    insights = await provider.get_insights(token, campaign.external_campaign_id or campaign.id)
    metric = MarketingMetric(
        organization_id=business.organization_id,
        business_id=business.id,
        campaign_id=campaign.id,
        metric_date=date.today(),
        channel=campaign.provider,
        spend=insights["spend"],
        impressions=insights["impressions"],
        clicks=insights["clicks"],
        conversions=insights["conversions"],
        platform_reported_revenue=insights["platform_reported_revenue"],
        is_simulated=insights["is_simulated"],
    )
    db.add(metric)
    db.commit()
    return {"synced": True, "is_simulated": insights["is_simulated"], "insights": insights}
