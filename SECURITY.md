# Security & Governance Architecture — OmniFlow (MetaOS)

## 1. Authentication & Authorization
- **Password Hashing**: `bcrypt` with per-password random salt (`app/core/security.py`).
- **JWT Tokens**: Signed with `HS256` (`SECRET_KEY`), configurable expiration (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- **RBAC**: `OrganizationMember.role` enforces `owner`, `marketing_manager`, and `analyst` permissions via `require_roles(...)`.
- **Tenant Isolation**: Every business query filters by `organization_id` from the authenticated user's verified membership (`get_scoped_business`).

## 2. Secret & Credential Protection
- Integration OAuth tokens are encrypted at rest using **Fernet** (`cryptography.fernet.Fernet`) derived from `ENCRYPTION_KEY` / `SECRET_KEY`.
- No plaintext API secrets are stored in code or database tables.

## 3. Deterministic Execution Safety Layer
- `app/services/governance.py` (`evaluate_campaign_action`) runs **deterministically in Python** before any external provider call:
  1. **Emergency Stop**: Immediately blocks all actions if `business.emergency_stop` is `True`.
  2. **Budget Caps**: Blocks actions exceeding `max_daily_budget` or disallowed `allowed_objectives`.
  3. **Autonomy Mode Enforcement**: Enforces `advisory` / `approval` human gates and `require_approval_above` thresholds even in `autonomous` mode.
- Every sensitive action writes an immutable `AuditLog` record.
