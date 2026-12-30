from typing import Any

from sqlalchemy import JSON, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class IdempotencyRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "idempotency_records"
    __table_args__ = (
        UniqueConstraint("business_id", "endpoint", "idempotency_key", name="uq_idempotency_key"),
    )

    business_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    endpoint: Mapped[str] = mapped_column(String(120), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    response_status: Mapped[int] = mapped_column(Integer, default=200, nullable=False)
    response_body: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)


def get_idempotent_response(
    db: Session, *, business_id: str, endpoint: str, key: str | None
) -> IdempotencyRecord | None:
    if not key:
        return None
    return (
        db.query(IdempotencyRecord)
        .filter(
            IdempotencyRecord.business_id == business_id,
            IdempotencyRecord.endpoint == endpoint,
            IdempotencyRecord.idempotency_key == key,
        )
        .first()
    )


def save_idempotent_response(
    db: Session,
    *,
    business_id: str,
    endpoint: str,
    key: str | None,
    status_code: int,
    body: dict[str, Any],
) -> None:
    if not key:
        return
    record = IdempotencyRecord(
        business_id=business_id,
        endpoint=endpoint,
        idempotency_key=key,
        response_status=status_code,
        response_body=body,
    )
    db.add(record)
    db.commit()
