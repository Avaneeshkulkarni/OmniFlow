# Development Roadmap, Milestones & Risk Assessment — OmniFlow (MetaOS)

## 1. Integration Dependency Assessment

| Integration | Status | Credentials / Dependencies Required | Fallback Strategy |
|---|---|---|---|
| **PostgreSQL + pgvector** | External service | `DATABASE_URL` (PostgreSQL 16+ with `pgvector` extension) | SQLite (`omniflow_dev.db`) for local dev & pytest |
| **Redis + Celery** | External service | `REDIS_URL` | FastAPI `BackgroundTasks` / synchronous test runner |
| **Gemini LLM** | External API | `GEMINI_API_KEY` | `MockLLMProvider` for deterministic testing & offline dev |
| **OpenAI LLM** | External API | `OPENAI_API_KEY` | `MockLLMProvider` |
| **Meta Marketing API** | External API | `META_APP_ID`, `META_APP_SECRET`, OAuth user token with `ads_management`, `ads_read` | `MockAdvertisingProvider` (explicitly labelled simulated) |
| **Meta/Social Publishing** | External API | Page/IG/LinkedIn/X OAuth tokens & app review | `MockSocialPublishingProvider` (explicitly labelled simulated) |
| **S3 Object Storage** | External service | `S3_ENDPOINT_URL`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET` | Local `./storage/` directory |

---

## 2. Development Milestones

- **Phase 1 — Foundation (Current)**: Repo structure, FastAPI + SQLAlchemy + Alembic, JWT Auth + RBAC + Multi-tenancy, Business Onboarding, Brand Identity Profile, Budget Constraints, LLM Provider abstraction, React + TypeScript + Vite Control Room UI & Overview Dashboard, Unit/API Tests.
- **Phase 2 — Agent Infrastructure**: LangGraph Central Orchestrator, Agent Registry, Persistent State, Tool-Calling, Approval Queue, Marketing Memory (`pgvector`), AI Command Center & Agent Management UI.
- **Phase 3 — Marketing Intelligence & Strategy**: Intelligence Agent (traceable web research, SWOT, personas, competitor analysis), Strategy Agent (plans, funnels, calendars), Marketing Reports.
- **Phase 4 — Creative Studio & Social Automation**: Brand-aware AI Poster/Image generation, Platform-specific adaptation, Multilingual captions, Festival Calendar, Social Publishing adapters.
- **Phase 5 — Meta Advertising Integration**: Meta OAuth flow, Ad Account sync, Campaign/AdSet/Ad CRUD, Creative upload, Insights ingestion.
- **Phase 6 — Autonomous Growth**: Analytics Agent (ROAS/CAC/Attribution), Optimization Agent (evidence-based scaling/pausing), Experimentation Engine (statistical significance), Fatigue & Anomaly Detection.
- **Phase 7 — Advanced Intelligence**: Marketing Sandbox (forecasting & scenario comparison), Cross-channel Attribution, Knowledge Graph, Google/TikTok/LinkedIn Ads adapters.

---

## 3. Risk & Feasibility Assessment

| Risk | Impact | Mitigation |
|---|---|---|
| **Local environment lacks Docker/Postgres/Redis** | Cannot run Postgres/Redis containers directly on this host without installation | Dual-compatible SQLAlchemy setup (PostgreSQL + `pgvector` in prod/Docker, SQLite for local dev/CI) and `docker-compose.yml` ready for deployment |
| **External API credentials unavailable (Meta, Gemini, OpenAI)** | Live ad spend or LLM calls cannot execute without user keys | Provider-independent interfaces with explicit `Mock*Provider` implementations clearly labelled as `simulated` |
| **Autonomous budget overspend or policy violation** | Financial loss or ad account suspension | Deterministic `SafetyGovernanceService` + `budget_constraints` + `emergency_stop` enforced in code before any provider call |
| **LLM hallucinating campaign metrics** | Misleading analytics or bad optimization decisions | Strict separation: Analytics read only from verified DB/provider metrics; Optimization requires minimum sample thresholds |
