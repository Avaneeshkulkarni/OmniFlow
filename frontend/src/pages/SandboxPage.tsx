import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Activity, AlertCircle, Plus, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

interface ScenarioDraft {
  name: string;
  daily_budget: number;
  campaigns_count: number;
  days: number;
}

export function SandboxPage() {
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [scenarios, setScenarios] = useState<ScenarioDraft[]>([
    { name: "Focused Single Campaign", daily_budget: 1000, campaigns_count: 1, days: 30 },
    { name: "Split 2-Campaign Test", daily_budget: 1000, campaigns_count: 2, days: 30 },
  ]);

  const simMutation = useMutation({
    mutationFn: () => api.simulateSandbox(businessId!, scenarios),
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Marketing Sandbox</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Configure custom budget &amp; campaign scenarios to forecast outcomes with uncertainty intervals.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() =>
              setScenarios((prev) => [
                ...prev,
                { name: `Scenario ${prev.length + 1}`, daily_budget: 750, campaigns_count: 1, days: 30 },
              ])
            }
            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-2 text-xs hover:bg-slate-800"
          >
            <Plus className="h-3.5 w-3.5" /> Add Scenario
          </button>
          <button
            type="button"
            onClick={() => simMutation.mutate()}
            disabled={simMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
          >
            <Activity className="h-4 w-4" />
            Compare Scenarios
          </button>
        </div>
      </div>

      <div className="space-y-2">
        {scenarios.map((sc, idx) => (
          <div
            key={idx}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-3 grid grid-cols-1 md:grid-cols-5 gap-2 items-center text-xs"
          >
            <input
              value={sc.name}
              onChange={(e) =>
                setScenarios((prev) => prev.map((s, i) => (i === idx ? { ...s, name: e.target.value } : s)))
              }
              className="md:col-span-2 rounded border border-slate-700 bg-transparent px-2.5 py-1.5"
              placeholder="Scenario name"
            />
            <input
              type="number"
              min={10}
              value={sc.daily_budget}
              onChange={(e) =>
                setScenarios((prev) =>
                  prev.map((s, i) => (i === idx ? { ...s, daily_budget: Number(e.target.value) } : s))
                )
              }
              className="rounded border border-slate-700 bg-transparent px-2.5 py-1.5"
              placeholder="Daily Budget"
            />
            <input
              type="number"
              min={1}
              max={90}
              value={sc.days}
              onChange={(e) =>
                setScenarios((prev) =>
                  prev.map((s, i) => (i === idx ? { ...s, days: Number(e.target.value) } : s))
                )
              }
              className="rounded border border-slate-700 bg-transparent px-2.5 py-1.5"
              placeholder="Days"
            />
            <div className="flex items-center justify-between gap-2">
              <input
                type="number"
                min={1}
                value={sc.campaigns_count}
                onChange={(e) =>
                  setScenarios((prev) =>
                    prev.map((s, i) =>
                      i === idx ? { ...s, campaigns_count: Number(e.target.value) } : s
                    )
                  )
                }
                className="w-16 rounded border border-slate-700 bg-transparent px-2 py-1.5"
                title="Campaigns count"
              />
              {scenarios.length > 1 && (
                <button
                  type="button"
                  onClick={() => setScenarios((prev) => prev.filter((_, i) => i !== idx))}
                  className="p-1.5 text-rose-400 hover:bg-rose-950/40 rounded"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      {simMutation.data && (
        <div className="space-y-4">
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-300 flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {simMutation.data.basis_note}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {simMutation.data.scenarios.map((sc) => (
              <div
                key={sc.name}
                className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-2 text-xs"
              >
                <div className="font-semibold text-sm">{sc.name}</div>
                <div className="text-slate-400">Total Spend: ₹{sc.total_budget.toLocaleString()}</div>
                <div>
                  Projected Conversions:{" "}
                  <span className="font-semibold text-indigo-400">
                    {sc.projected_conversions_low} – {sc.projected_conversions_high}
                  </span>{" "}
                  (mid: {sc.projected_conversions_mid})
                </div>
                <div>Projected ROAS: {sc.projected_roas_mid}x</div>
                <div>Projected CAC: ₹{sc.projected_cac_mid}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
