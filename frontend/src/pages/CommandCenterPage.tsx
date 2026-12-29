import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Clock, Send, ShieldAlert, XCircle } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

const SUGGESTED_COMMANDS = [
  "Launch a purchase campaign for clothing targeting ages 18-35 with ₹1,000 daily budget",
  "Create a brand awareness strategy and 5 creative concepts for our festive collection",
  "Plan a lead generation funnel with A/B audience testing",
];

export function CommandCenterPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [objective, setObjective] = useState("");
  const [dailyBudget, setDailyBudget] = useState(1000);
  const [campaignObjective, setCampaignObjective] = useState("sales");

  const { data: runs = [] } = useQuery({
    queryKey: ["agent-runs", businessId],
    queryFn: () => api.listAgentRuns(businessId!),
    enabled: Boolean(businessId),
  });

  const { data: approvals = [] } = useQuery({
    queryKey: ["approvals", businessId],
    queryFn: () => api.listApprovals(businessId!),
    enabled: Boolean(businessId),
  });

  const commandMutation = useMutation({
    mutationFn: () =>
      api.executeCommand(businessId!, {
        objective,
        proposed_daily_budget: dailyBudget,
        campaign_objective: campaignObjective,
      }),
    onSuccess: () => {
      setObjective("");
      queryClient.invalidateQueries({ queryKey: ["agent-runs", businessId] });
      queryClient.invalidateQueries({ queryKey: ["approvals", businessId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", businessId] });
    },
  });

  const decideMutation = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: "approved" | "rejected" }) =>
      api.decideApproval(businessId!, id, decision),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["approvals", businessId] });
      queryClient.invalidateQueries({ queryKey: ["agent-runs", businessId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", businessId] });
    },
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!objective.trim()) return;
    commandMutation.mutate();
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">AI Command Center</h1>
        <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
          Submit a marketing objective to the LangGraph Central Orchestrator. All actions pass through Safety & Governance.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4"
      >
        <textarea
          required
          rows={3}
          value={objective}
          onChange={(e) => setObjective(e.target.value)}
          placeholder="Describe your marketing objective in natural language..."
          className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400">Daily Budget:</span>
            <input
              type="number"
              min={1}
              value={dailyBudget}
              onChange={(e) => setDailyBudget(Number(e.target.value))}
              className="w-28 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-2.5 py-1.5 text-sm"
            />
          </div>
          <select
            value={campaignObjective}
            onChange={(e) => setCampaignObjective(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-2.5 py-1.5 text-sm"
          >
            <option value="sales" className="bg-slate-900">sales</option>
            <option value="leads" className="bg-slate-900">leads</option>
            <option value="traffic" className="bg-slate-900">traffic</option>
            <option value="awareness" className="bg-slate-900">awareness</option>
          </select>
          <button
            type="submit"
            disabled={commandMutation.isPending}
            className="ml-auto inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {commandMutation.isPending ? "Orchestrating..." : "Run Workflow"}
          </button>
        </div>

        <div className="flex flex-wrap gap-2 pt-1">
          {SUGGESTED_COMMANDS.map((cmd) => (
            <button
              key={cmd}
              type="button"
              onClick={() => setObjective(cmd)}
              className="text-[11px] px-2.5 py-1 rounded-full border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-left"
            >
              {cmd}
            </button>
          ))}
        </div>
      </form>

      {approvals.filter((a) => a.status === "pending").length > 0 && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-5 space-y-3">
          <h2 className="text-sm font-semibold flex items-center gap-2 text-amber-400">
            <Clock className="h-4 w-4" /> Pending Human Approvals
          </h2>
          {approvals
            .filter((a) => a.status === "pending")
            .map((req) => (
              <div
                key={req.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3"
              >
                <div>
                  <div className="text-sm font-medium">{req.summary}</div>
                  <div className="text-xs text-slate-500">
                    Action: {req.action_type} · Estimated Daily Spend: ₹{req.estimated_spend}
                  </div>
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => decideMutation.mutate({ id: req.id, decision: "approved" })}
                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 px-3 py-1.5 text-xs font-medium text-white"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => decideMutation.mutate({ id: req.id, decision: "rejected" })}
                    className="inline-flex items-center gap-1 rounded-lg bg-rose-600 hover:bg-rose-500 px-3 py-1.5 text-xs font-medium text-white"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Reject
                  </button>
                </div>
              </div>
            ))}
        </div>
      )}

      <div className="space-y-4">
        <h2 className="text-sm font-semibold">Workflow Execution History</h2>
        {runs.length === 0 ? (
          <p className="text-xs text-slate-500">No orchestrator runs yet.</p>
        ) : (
          runs.map((run) => (
            <div
              key={run.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="font-medium text-sm">{run.objective}</div>
                <span className="text-[11px] uppercase px-2 py-0.5 rounded-full bg-indigo-500/15 text-indigo-400 font-semibold">
                  {run.status}
                </span>
              </div>

              {run.output_payload?.governance_reason != null && (
                <div className="text-xs flex items-center gap-1.5 text-slate-400">
                  <ShieldAlert className="h-3.5 w-3.5 text-amber-400" />
                  Governance ({String(run.output_payload.governance_decision)}):{" "}
                  {String(run.output_payload.governance_reason)}
                </div>
              )}

              {Boolean(
                run.output_payload?.intelligence_summary ||
                  run.output_payload?.strategy_summary ||
                  run.output_payload?.creative_summary
              ) && (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs">
                  {run.output_payload?.intelligence_summary != null && (
                    <div className="rounded-lg bg-slate-50 dark:bg-slate-950/60 p-2.5 border border-slate-200 dark:border-slate-800">
                      <div className="font-semibold text-slate-300 mb-1">Intelligence Output</div>
                      <p className="text-slate-400">{String(run.output_payload.intelligence_summary)}</p>
                    </div>
                  )}
                  {run.output_payload?.strategy_summary != null && (
                    <div className="rounded-lg bg-slate-50 dark:bg-slate-950/60 p-2.5 border border-slate-200 dark:border-slate-800">
                      <div className="font-semibold text-slate-300 mb-1">Strategy Output</div>
                      <p className="text-slate-400">{String(run.output_payload.strategy_summary)}</p>
                    </div>
                  )}
                  {run.output_payload?.creative_summary != null && (
                    <div className="rounded-lg bg-slate-50 dark:bg-slate-950/60 p-2.5 border border-slate-200 dark:border-slate-800">
                      <div className="font-semibold text-slate-300 mb-1">Creative Output</div>
                      <p className="text-slate-400">{String(run.output_payload.creative_summary)}</p>
                    </div>
                  )}
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-5 gap-2">
                {run.tasks.map((task) => (
                  <div
                    key={task.id}
                    className="rounded-lg border border-slate-200 dark:border-slate-800 p-2.5 text-xs bg-slate-50 dark:bg-slate-950/50"
                  >
                    <div className="font-semibold text-indigo-400">
                      {task.step_order}. {task.agent_name}
                    </div>
                    <div className="text-slate-400 mt-1 line-clamp-2">{task.description}</div>
                    <div className="mt-1.5 text-[10px] uppercase font-medium text-emerald-400">
                      {task.status}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
