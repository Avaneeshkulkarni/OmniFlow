# Database Schema — OmniFlow (MetaOS)

## 1. Design Principles

- **Normalized Relational Schema** targeting PostgreSQL 16 + `pgvector` (with SQLite compatibility for local dev/testing).
- **Strict Multi-Tenant Isolation**: Every business-scoped table carries `organization_id` (and `business_id` where applicable).
- **Auditability & Soft Deletion**: `created_at`, `updated_at`, and `deleted_at` timestamps on core entities; immutable `audit_logs`.
- **No Plaintext Secrets**: `integration_credentials` stores Fernet-encrypted tokens/secrets (`encrypted_access_token`, `encrypted_refresh_token`).

---

## 2. Entity-Relationship Diagram (Core & Extensible Tables)

```mermaid
erDiagram
    organizations ||--o{ organization_members : has
    users ||--o{ organization_members : belongs_to
    organizations ||--o{ business_profiles : owns
    business_profiles ||--|| brand_identity_profiles : defines
    business_profiles ||--o{ connected_accounts : links
    connected_accounts ||--|| integration_credentials : secures
    business_profiles ||--o{ marketing_goals : sets
    marketing_goals ||--o{ marketing_strategies : generates
    business_profiles ||--o{ campaigns : runs
    campaigns ||--o{ ad_sets : contains
    ad_sets ||--o{ advertisements : contains
    business_profiles ||--o{ creative_assets : stores
    creative_assets ||--o{ creative_variations : derives
    business_profiles ||--o{ social_posts : drafts
    social_posts ||--o{ social_schedules : schedules
    social_schedules ||--o{ publishing_records : logs
    campaigns ||--o{ marketing_metrics : records
    business_profiles ||--o{ audience_segments : targets
    business_profiles ||--o{ experiments : conducts
    experiments ||--o{ experiment_variants : tests
    business_profiles ||--o{ optimization_recommendations : receives
    optimization_recommendations ||--o{ optimization_actions : triggers
    business_profiles ||--o{ agent_runs : executes
    agent_runs ||--o{ agent_tasks : spawns
    agent_runs ||--o{ agent_messages : logs
    business_profiles ||--o{ agent_memories : persists
    business_profiles ||--o{ approval_requests : gates
    organizations ||--o{ audit_logs : audits
    business_profiles ||--|| budget_constraints : enforces
    organizations ||--o{ notifications : alerts
    business_profiles ||--o{ competitor_profiles : tracks
    business_profiles ||--o{ marketing_reports : generates
```

---

## 3. Core Tables Implemented in Phase 1

1. `users` — User accounts, Argon2/bcrypt password hashes, active status.
2. `organizations` — Tenant root (startup, brand, or agency).
3. `organization_members` — RBAC join table (`owner`, `marketing_manager`, `analyst`).
4. `business_profiles` — Business workspaces under an organization (industry, website, currency, autonomy mode, emergency stop flag).
5. `brand_identity_profiles` — Company name, logo URL, brand colors (JSON), fonts, guidelines, tone, target customers, products/services.
6. `budget_constraints` — Deterministic safety limits (max daily budget, max monthly budget, max campaign spend, max % increase, approval threshold).
7. `audit_logs` — Immutable action trail (`actor_type`, `actor_id`, `action`, `resource_type`, `resource_id`, `metadata`).
8. `marketing_goals`, `campaigns`, `agent_runs`, `approval_requests`, `marketing_metrics`, `integration_credentials` — Core operational tables scaffolded for Phase 1–2 continuity.
