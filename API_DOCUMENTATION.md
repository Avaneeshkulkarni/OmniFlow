# API Documentation — OmniFlow (MetaOS)

Base URL: `/api/v1`

## System
- `GET /api/v1/system/health` — Health check (`{"status": "ok", "service": "omniflow-backend"}`)
- `POST /api/v1/system/llm-test` *(Auth required)* — Test `LLMProvider` abstraction (`mock`, `gemini`, `openai`)

## Authentication & Multi-Tenancy
- `POST /api/v1/auth/register` — Register user + create organization (`owner` role) + return JWT bearer token
- `POST /api/v1/auth/login` — Authenticate and return JWT bearer token
- `GET /api/v1/auth/me` *(Auth required)* — Return current user and organization memberships

## Businesses & Governance
*(All scoped by `X-Organization-Id` or user's primary organization; tenant-isolated)*
- `GET /api/v1/businesses` — List business workspaces in the organization
- `POST /api/v1/businesses` *(Owner / Marketing Manager)* — Create business workspace + default `BudgetConstraint`
- `GET /api/v1/businesses/{business_id}` — Get business workspace
- `PUT /api/v1/businesses/{business_id}/brand-identity` *(Owner / Marketing Manager)* — Create/update `BrandIdentityProfile`
- `GET /api/v1/businesses/{business_id}/brand-identity` — Get `BrandIdentityProfile`
- `PUT /api/v1/businesses/{business_id}/budget-constraints` *(Owner)* — Update deterministic `BudgetConstraint`
- `GET /api/v1/businesses/{business_id}/budget-constraints` — Get `BudgetConstraint`
- `POST /api/v1/businesses/{business_id}/emergency-stop?active=true|false` *(Owner / Marketing Manager)* — Toggle global emergency stop
- `GET /api/v1/businesses/{business_id}/dashboard` — Aggregated KPI summary (`spend`, `impressions`, `clicks`, `conversions`, `CTR`, `CPC`, `CPA`, `ROAS`, `is_data_simulated`, `recent_audit_actions`)

## Agents, Orchestrator, Approvals & Memory (Phase 2)
- `GET /api/v1/businesses/{business_id}/agents` — List all 9 registered agents, tools, permissions, run counts, and enabled state
- `PATCH /api/v1/businesses/{business_id}/agents/{agent_name}` *(Owner / Marketing Manager)* — Enable/disable or configure an agent
- `POST /api/v1/businesses/{business_id}/command` *(Owner / Marketing Manager)* — Execute a natural language objective via the LangGraph Central Orchestrator
- `GET /api/v1/businesses/{business_id}/agent-runs` — List workflow runs and ordered `AgentTask` steps
- `GET /api/v1/businesses/{business_id}/approvals` — List approval requests
- `POST /api/v1/businesses/{business_id}/approvals/{approval_id}/decide` *(Owner / Marketing Manager)* — Approve or reject a pending request
- `GET /api/v1/businesses/{business_id}/memory?q=...` — Search persistent Marketing Memory
- `POST /api/v1/businesses/{business_id}/memory` *(Owner / Marketing Manager)* — Record a new Marketing Memory insight

## Marketing Intelligence, Strategy, Competitors & Reports (Phase 3)
- `GET /api/v1/businesses/{business_id}/intelligence` & `POST /intelligence/generate` — List/generate SWOT & market intelligence reports
- `GET /api/v1/businesses/{business_id}/audiences` & `POST /audiences` — List/create audience personas
- `GET /api/v1/businesses/{business_id}/competitors` & `POST /competitors` — List/create competitor profiles
- `GET /api/v1/businesses/{business_id}/strategies` & `POST /strategies/generate` — List/generate budget-capped strategies & 4-week calendars
- `GET /api/v1/businesses/{business_id}/reports` & `POST /reports/generate` — List/generate daily, weekly, or monthly reports

## Creative Studio & Social Media (Phase 4)
- `GET /api/v1/businesses/{business_id}/creatives` & `POST /creatives/generate` — List/generate brand-aware posters, multilingual copy, and platform variations
- `GET /api/v1/businesses/{business_id}/social-posts` & `POST /social-posts` — List/create social drafts & scheduled posts
- `POST /api/v1/businesses/{business_id}/social-posts/{post_id}/publish` — Publish via `SocialPublishingProvider` (blocked if `emergency_stop` is active)
- `GET /api/v1/businesses/{business_id}/calendar` — Retrieve business-relevant festival & event calendar

## Integrations & Campaigns (Phase 5)
- `GET /api/v1/businesses/{business_id}/integrations` & `POST /integrations/connect-demo` — List connected accounts or connect a simulated Demo Meta Ad Account
- `GET /api/v1/businesses/{business_id}/integrations/meta/oauth-url` — Check Meta OAuth configuration status & URL
- `GET /api/v1/businesses/{business_id}/campaigns` & `POST /campaigns` — List or create campaigns (enforces `evaluate_campaign_action`)
- `POST /api/v1/businesses/{business_id}/campaigns/{campaign_id}/pause` & `/resume` — Pause or resume campaigns (blocked on `emergency_stop`)
- `POST /api/v1/businesses/{business_id}/campaigns/{campaign_id}/sync-insights` — Ingest campaign insights into `MarketingMetric`

## Autonomous Growth & Sandbox (Phase 6–7)
- `GET /api/v1/businesses/{business_id}/analytics` — Channel breakdown separating platform-reported vs verified business revenue
- `GET /api/v1/businesses/{business_id}/optimizations`, `POST /optimizations/analyze`, `POST /optimizations/{id}/apply` — Evidence-based optimization proposals
- `GET/POST /api/v1/businesses/{business_id}/experiments` & `POST /experiments/{id}/evaluate` — Statistical A/B experimentation (two-proportion z-test)
- `POST /api/v1/businesses/{business_id}/sandbox/simulate` — Budget & campaign structure scenario forecasting
