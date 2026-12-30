# Root Cause Analysis (Phase 0 Baseline)

1. **Orchestrator Lacks Dynamic Intent Routing**: `backend/app/agents/orchestrator.py` currently executes a fixed sequence (`observe_memory` → `plan_and_create` → `safety_gate`) for every command. It does not classify user intent (e.g. analytics query vs. creative request vs. optimization vs. full campaign launch) or selectively dispatch only the relevant agents out of the 9 registered agents.
2. **Missing Idempotency & Request Correlation**: Mutating endpoints (`POST /campaigns`, `POST /command`, `POST /social-posts/{id}/publish`) lack an `Idempotency-Key` guard, risking duplicate records on client retries.
3. **Configurable Sandbox & Analytics Filtering**: `SandboxPage.tsx` sends 3 hardcoded scenarios rather than user-configurable inputs; `AnalyticsPage.tsx` lacks date-range (`start_date`, `end_date`) and comparison-period filters.
4. **Reports Export Missing**: `ReportsPage.tsx` displays generated reports in-page but has no CSV or PDF download.
5. **Social Publishing**: `publish_social_post` is wired only to `MockSocialPublishingProvider` without an explicit Meta/Graph Page/IG publishing adapter when live Meta credentials exist.
6. **Frontend Vitest Sandbox Note**: `vitest run` passes `src/App.test.tsx` but logs a Windows sandbox `EPERM` warning when traversing up to `C:\Users\avane\package.json`.
