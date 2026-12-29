# Agent Architecture — OmniFlow (MetaOS)

## 1. Design Philosophy

OmniFlow does **not** use 8 independent chatbots. Every agent is a typed node in a **LangGraph** state machine with:
- Explicit input/output Pydantic schemas
- Scoped tool access and permissions
- Persistent state checkpointing (recoverable execution)
- Mandatory routing through the **Safety & Governance Agent** before any external side effect

---

## 2. Agent Roster

| Agent | Role | Key Inputs | Structured Outputs |
|---|---|---|---|
| **Central Orchestrator** | Task decomposition, dependency graph, conditional routing, retries, mode enforcement | User objective, workspace state, autonomy mode | Execution plan, task DAG, status updates |
| **Marketing Intelligence** | Market/industry research, personas, SWOT, competitor positioning (source-traceable) | Business profile, website, market | `IntelligenceReport` with citations & timestamps |
| **Marketing Strategy** | Channel mix, funnel design, budget allocation, campaign calendar | Intelligence report, budget, goals | `MarketingStrategyPlan` |
| **Creative Intelligence** | Copy, headlines, CTAs, poster/image concepts, fatigue checks, brand compliance | Brand Identity Profile, strategy | `CreativeBundle` (platform-adapted variants) |
| **Campaign Execution** | Translates approved plans into provider-agnostic campaign/ad-set/ad calls | Approved campaign spec, provider adapter | `ExecutionResult` + external IDs |
| **Analytics** | Normalizes metrics (ROAS, CAC, CTR, CPC, CPM, CPA), separates platform vs verified revenue | Provider insights, date range | `AnalyticsSummary` |
| **Optimization** | Evidence-based budget/bid/placement/creative recommendations with confidence thresholds | Analytics summary, min-data thresholds | `OptimizationProposal` (What/Why/Evidence/Risk) |
| **Safety & Governance** | Deterministic validation: budgets, permissions, policy checks, rate limits, emergency stop | Proposed action, workspace constraints | `GovernanceDecision` (`allow`, `require_approval`, `block`) |
| **Marketing Memory** | Hybrid retrieval (PostgreSQL + `pgvector`) of past campaigns, experiments, and outcomes | Query context, `business_id` | `MemoryContext` (what worked / failed) |

---

## 3. Agent Interaction Diagram

```mermaid
flowchart TD
    User(["User / Business Objective"]) --> Orch["Central Orchestrator (LangGraph)"]

    Orch --> Mem["Marketing Memory Agent (pgvector + Postgres)"]
    Mem --> Orch

    Orch --> Intel["Marketing Intelligence Agent"]
    Intel --> Strat["Marketing Strategy Agent"]
    Strat --> Creat["Creative Intelligence Agent"]
    Creat --> Camp["Campaign Execution Agent"]

    Camp --> Safety{"Safety & Governance Agent"}
    Opt["Optimization Agent"] --> Safety

    Safety -->|"Block (Budget/Policy/Emergency Stop)"| Orch
    Safety -->|"Require Approval (Advisory/Approval Mode)"| Human(["Human Approval Queue"])
    Human -->|"Approved"| Exec["Provider Adapter (Meta / Social / Mock)"]
    Human -->|"Rejected"| Orch
    Safety -->|"Allow (Autonomous within limits)"| Exec

    Exec --> Analytics["Analytics Agent"]
    Analytics --> Opt
    Analytics --> Mem
    Opt --> Mem
```
