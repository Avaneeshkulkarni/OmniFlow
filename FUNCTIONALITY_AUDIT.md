# OmniFlow (MetaOS) — Functionality Audit (Phase 0 Baseline)

## 1. Baseline Verification Results
- **Backend `pytest`**: 17 passed, 0 failed (`tests/test_phase1_api.py` through `tests/test_phase6_growth.py`, `tests/test_creative_studio_v2.py`).
- **Backend `ruff check app tests`**: All checks passed.
- **Frontend `tsc && vite build`**: Production bundle builds cleanly.
- **Environment**: Python 3.13.7 (`backend/.venv`), Node v22.14.0, SQLite (`omniflow_dev.db`) local dev database; Docker, PostgreSQL, and Redis are not installed locally. `backend/.env` has `DEFAULT_LLM_PROVIDER=gemini` (`gemini-3.5-flash-lite`), `META_APP_ID`, and `META_APP_SECRET`.

---

## 2. Frontend-to-Backend Mapping

| Frontend Page | Primary Backend Endpoints | Status |
|---|---|---|
| `OverviewPage.tsx` | `GET /businesses`, `GET /businesses/{id}/dashboard` | Working (shows 0 / simulated notice until live metrics ingested) |
| `CommandCenterPage.tsx` | `POST /businesses/{id}/command`, `GET /agent-runs`, `GET /approvals`, `POST /approvals/{id}/decide` | **Gap**: `orchestrator.py` always runs the same fixed 3-node sequence regardless of intent |
| `IntelligencePage.tsx` | `GET/POST /businesses/{id}/intelligence*`, `GET /audiences` | Working with Gemini JSON + fallback; refresh/delete missing |
| `StrategyPage.tsx` | `GET/POST /businesses/{id}/strategies*` | Working with Gemini JSON + budget cap; strategy comparison/edit missing |
| `CampaignsPage.tsx` | `GET/POST /businesses/{id}/campaigns*`, `/pause`, `/resume`, `/sync-insights` | Working with Meta/Mock; AdSet/Ad creation & targeting missing |
| `CreativeStudioPage.tsx` | `/api/v1/creative/*` (brand, assets, templates, designs, generate, adapt) | Working Fabric.js v6 editor + 32 templates + AI 3-concept + PNG/JPEG/PDF export |
| `SocialMediaPage.tsx` | `/businesses/{id}/social-posts*`, `/generate-caption`, `/calendar` | **Gap**: Publishing uses `MockSocialPublishingProvider` only; scheduling/cancel missing |
| `AnalyticsPage.tsx` | `GET /businesses/{id}/analytics`, `/optimizations*` | **Gap**: Date-range filters & comparison periods missing |
| `ExperimentsPage.tsx` | `GET/POST /businesses/{id}/experiments*`, `/evaluate` | Working two-proportion z-test; variant metric update UI missing |
| `SandboxPage.tsx` | `POST /businesses/{id}/sandbox/simulate` | **Gap**: Scenarios are hardcoded buttons on frontend; user-configurable inputs missing |
| `CompetitorsPage.tsx` | `GET/POST /businesses/{id}/competitors` | Manual entry works; automated comparison/web research missing |
| `MemoryPage.tsx` | `GET/POST /businesses/{id}/memory` | Keyword search works; vector search & auto-recording from runs missing |
| `ReportsPage.tsx` | `GET/POST /businesses/{id}/reports*` | **Gap**: PDF & CSV report download missing |
| `IntegrationsPage.tsx` | `GET /integrations`, `/meta/oauth-url`, `/integrations/meta/callback`, `/connect-demo` | Meta OAuth implemented (live callback untested without browser OAuth roundtrip) |
| `AgentsPage.tsx` | `GET/PATCH /businesses/{id}/agents*` | Working 9-agent registry & enable/disable; execution log viewer missing |
| `SettingsPage.tsx` | `GET/POST /businesses`, `PUT /brand-identity`, `POST /emergency-stop` | Working; `BudgetConstraint` editor UI missing |
