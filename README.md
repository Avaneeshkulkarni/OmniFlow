# OmniFlow (MetaOS) — Autonomous Marketing Operating System

OmniFlow (codenamed **MetaOS**) is an extensible, multi-tenant Autonomous AI Marketing Operating System designed to observe a business, plan marketing strategies, generate brand-consistent creatives, manage advertising campaigns across channels (starting with Meta Marketing API), monitor performance, run statistical experiments, and continuously optimize outcomes.

Operational Cycle:
`OBSERVE → UNDERSTAND → PLAN → CREATE → EXECUTE → MONITOR → OPTIMIZE → LEARN`

Operational Modes:
1. **Advisory Mode**: AI recommends actions; humans execute them.
2. **Approval Mode**: AI prepares actions and executes only after explicit human approval.
3. **Autonomous Mode**: AI independently performs permitted actions within strict deterministic budget, policy, and safety limits.

---

## Repository Structure

```text
OmniFlow/
├── backend/                  # FastAPI + SQLAlchemy + Alembic + LangGraph + Celery
│   ├── app/
│   │   ├── api/              # REST & WebSocket route handlers (v1)
│   │   ├── core/             # Config, security (JWT, Argon2/bcrypt, encryption), logging
│   │   ├── db/               # SQLAlchemy session, base, tenant-scoped helpers
│   │   ├── models/           # Normalized multi-tenant ORM models
│   │   ├── schemas/          # Pydantic v2 request/response & agent I/O schemas
│   │   ├── services/         # Deterministic business logic & governance
│   │   ├── providers/        # Provider-independent interfaces (LLM, Ads, Social, Image, Analytics)
│   │   └── agents/           # LangGraph orchestrator & specialized agents (Phase 2+)
│   ├── alembic/              # Database migrations
│   ├── tests/                # Pytest unit, API, DB, and safety tests
│   └── pyproject.toml
├── frontend/                 # React + TypeScript + Vite + Tailwind + Shadcn-style UI
│   ├── src/
│   │   ├── components/       # Reusable UI primitives & layout shell
│   │   ├── pages/            # 16-section SaaS control room views
│   │   ├── hooks/            # TanStack Query hooks
│   │   ├── stores/           # Zustand auth/workspace/UI state
│   │   ├── lib/              # API client & formatting helpers
│   │   └── types/            # TypeScript domain types
│   └── package.json
├── docker-compose.yml        # PostgreSQL (pgvector), Redis, Backend, Celery, Frontend
├── .env.example              # Environment variable template
└── *.md                      # Architecture, schema, security, API, and status docs
```

---

## Prerequisites & Local Setup

### Option A: Docker Compose (Recommended for full stack with PostgreSQL + pgvector + Redis)
```bash
cp .env.example .env
docker compose up --build
```

### Option B: Local Development (Python 3.13 + Node 22)

#### Backend
```powershell
cd backend
uv venv
.venv\Scripts\Activate.ps1
uv pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
*Note: If PostgreSQL is not running locally, the default `.env.example` uses a local SQLite database (`sqlite+aiosqlite:///./omniflow_dev.db` / `sqlite:///./omniflow_dev.db`) for zero-friction local development and testing, while production uses PostgreSQL + `pgvector`.*

#### Frontend
```powershell
cd frontend
npm install
npm run dev
```

---

## Documentation Index

- [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) — Platform architecture, layering, and deployment topology
- [AGENT_ARCHITECTURE.md](AGENT_ARCHITECTURE.md) — Multi-agent LangGraph orchestration, safety layer, and interactions
- [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) — Normalized multi-tenant PostgreSQL schema & ER diagram
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md) — Backend REST/WebSocket API reference
- [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md) — Provider interfaces, Meta OAuth/API setup, LLM & image providers
- [SECURITY.md](SECURITY.md) — Authentication, RBAC, tenant isolation, credential encryption, and safety controls
- [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) — Feature-by-feature implementation matrix
- [TESTING_REPORT.md](TESTING_REPORT.md) — Automated test coverage and verification results
- [ROADMAP.md](ROADMAP.md) — Phased development milestones and risk assessment
