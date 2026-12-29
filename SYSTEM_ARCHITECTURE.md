# System Architecture — OmniFlow (MetaOS)

## 1. Repository Assessment (Initial State)

- **Workspace**: `C:\Users\avane\OneDrive\Desktop\Projects\OmniFlow`
- **Initial State**: Clean, newly initialized Git repository (`main` branch, 0 commits, no pre-existing application code).
- **Available Local Runtimes**: Python 3.13.7, `uv`, `pip`, Node.js v22.14.0, npm 11.4.2.
- **Unavailable Locally**: `docker`, `psql`, `redis-server`, `pnpm` are not installed on the host machine. Therefore, the architecture supports both containerized PostgreSQL (`pgvector`) + Redis + Celery via `docker-compose.yml` **and** a local SQLite/in-memory fallback for immediate development and automated testing.

---

## 2. Architectural Principles

1. **Strict Separation of Concerns**:
   - **UI Layer (React)**: Presentation, state management (Zustand), server cache (TanStack Query), routing, and visualizations (Recharts). Zero business logic inside React components.
   - **API Layer (FastAPI)**: Request validation (Pydantic v2), JWT authentication, RBAC, tenant context injection, rate limiting, and REST/WebSocket endpoints.
   - **Deterministic Service & Governance Layer**: Budget limits, permission checks, approval gates, audit logging, and idempotency live in deterministic Python services — never inside LLM prompts.
   - **Provider Abstraction Layer**: Clean interfaces (`AdvertisingProvider`, `SocialPublishingProvider`, `LLMProvider`, `ImageGenerationProvider`, `AnalyticsProvider`) decouple business logic and agents from Meta, Google, OpenAI, or Gemini.
   - **Agent Orchestration Layer (LangGraph)**: Stateful, recoverable multi-agent workflows communicating via structured JSON/Pydantic schemas.

2. **Multi-Tenant Isolation**:
   - Every tenant-owned table includes `organization_id` (and `business_id` where workspace-scoped).
   - Queries are scoped by authenticated user membership and role (`owner`, `marketing_manager`, `analyst`).

3. **Safety-First Execution**:
   - Agents never call external ad/social APIs directly. All high-impact mutations pass through the **Safety & Governance** validation layer and **Approval** gate according to the workspace's operational mode (`advisory`, `approval`, `autonomous`).
   - A global **Emergency Stop** flag halts autonomous execution immediately.

---

## 3. High-Level System Topology

```mermaid
flowchart TB
    subgraph Client["Frontend (React + TypeScript + Vite)"]
        UI["16-Module Control Room UI"]
        Store["Zustand + TanStack Query"]
    end

    subgraph API["Backend API (FastAPI + Pydantic)"]
        Auth["JWT Auth + RBAC + Tenant Isolation"]
        REST["REST API (/api/v1)"]
        WS["WebSockets (Live Agent & Campaign Updates)"]
    end

    subgraph Core["Deterministic Services & Governance"]
        Gov["Safety & Governance Engine"]
        Bud["Budget Guardian"]
        Aud["Audit Logger & Approval Queue"]
    end

    subgraph Agents["Multi-Agent Engine (LangGraph)"]
        Orch["Central Orchestrator"]
        Spec["8 Specialized Agents"]
    end

    subgraph Providers["Provider Adapters"]
        LLM["LLMProvider (Gemini / OpenAI / Mock)"]
        Ads["AdvertisingProvider (Meta / Mock)"]
        Social["SocialPublishingProvider (Meta / LinkedIn / X / Mock)"]
        Img["ImageGenerationProvider"]
    end

    subgraph Data["Data & Async Infrastructure"]
        PG["PostgreSQL + pgvector"]
        Redis["Redis + Celery Workers"]
        S3["S3-Compatible Object Storage"]
    end

    UI --> Store --> REST
    UI --> WS
    REST --> Auth --> Core
    Core --> Agents
    Agents --> Gov
    Gov --> Providers
    Core --> PG
    Agents --> PG
    REST --> Redis --> Celery["Celery Workers"]
    Celery --> Providers
    Providers --> S3
```
