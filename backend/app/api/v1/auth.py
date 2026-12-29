import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import Organization, OrganizationMember, OrganizationRole, User
from app.schemas.common import (
    LoginRequest,
    MeResponse,
    OrganizationRead,
    RegisterRequest,
    TokenResponse,
    UserRead,
)
from app.services.governance import record_audit_log

router = APIRouter(prefix="/auth", tags=["auth"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "org"


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
    )
    db.add(user)
    db.flush()

    base_slug = _slugify(payload.organization_name)
    slug = base_slug
    counter = 1
    while db.query(Organization).filter(Organization.slug == slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    org = Organization(
        name=payload.organization_name,
        slug=slug,
        is_agency=payload.is_agency,
    )
    db.add(org)
    db.flush()

    membership = OrganizationMember(
        organization_id=org.id,
        user_id=user.id,
        role=OrganizationRole.OWNER.value,
    )
    db.add(membership)

    record_audit_log(
        db,
        organization_id=org.id,
        actor_type="user",
        actor_id=user.id,
        action="organization.registered",
        resource_type="organization",
        resource_id=org.id,
        details={"email": user.email, "is_agency": org.is_agency},
    )
    db.commit()

    token = create_access_token(subject=user.id, extra_claims={"org_id": org.id})
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    membership = (
        db.query(OrganizationMember).filter(OrganizationMember.user_id == user.id).first()
    )
    extra = {"org_id": membership.organization_id} if membership else {}
    token = create_access_token(subject=user.id, extra_claims=extra)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=MeResponse)
def me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeResponse:
    memberships = (
        db.query(OrganizationMember, Organization)
        .join(Organization, Organization.id == OrganizationMember.organization_id)
        .filter(OrganizationMember.user_id == current_user.id)
        .all()
    )
    orgs = [
        OrganizationRead(
            id=org.id,
            name=org.name,
            slug=org.slug,
            plan_tier=org.plan_tier,
            is_agency=org.is_agency,
            role=member.role,
        )
        for member, org in memberships
    ]
    return MeResponse(user=UserRead.model_validate(current_user), organizations=orgs)
