from collections.abc import Iterable

import jwt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.business import BusinessProfile
from app.models.user import OrganizationMember, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
        )
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = payload.get("sub")
        if not user_id:
            raise ValueError("Missing subject")
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from exc

    user = db.query(User).filter(User.id == user_id, User.deleted_at.is_(None)).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return user


def get_org_membership(
    x_organization_id: str | None = Header(default=None, alias="X-Organization-Id"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrganizationMember:
    query = db.query(OrganizationMember).filter(OrganizationMember.user_id == current_user.id)
    if x_organization_id:
        query = query.filter(OrganizationMember.organization_id == x_organization_id)
    membership = query.first()
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to organization",
        )
    return membership


def require_roles(allowed_roles: Iterable[str]):
    allowed = set(allowed_roles)

    def _checker(membership: OrganizationMember = Depends(get_org_membership)) -> OrganizationMember:
        if membership.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{membership.role}' lacks permission for this action",
            )
        return membership

    return _checker


def get_scoped_business(
    business_id: str,
    membership: OrganizationMember = Depends(get_org_membership),
    db: Session = Depends(get_db),
) -> BusinessProfile:
    business = (
        db.query(BusinessProfile)
        .filter(
            BusinessProfile.id == business_id,
            BusinessProfile.organization_id == membership.organization_id,
            BusinessProfile.deleted_at.is_(None),
        )
        .first()
    )
    if not business:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Business workspace not found",
        )
    return business
