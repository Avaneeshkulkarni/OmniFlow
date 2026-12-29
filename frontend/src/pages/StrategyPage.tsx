import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Compass } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function StrategyPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [objective, setObjective] = useState("sales");
  const [monthlyBudget, setMonthlyBudget] = useState(50000);
  const [audienceSummary, setAudienceSummary] = useState("Men and women aged 18-35");

  const { data: strategies = [] } = useQuery({
    queryKey: ["strategies", businessId],
    queryFn: () => api.listStrategies(businessId!),
    enabled: Boolean(businessId),
  });

  const genMutation = useMutation({
    mutationFn: () =>
      api.generateStrategy(businessId!, {
        objective,
        monthly_budget: monthlyBudget,
        target_audience_summary: audienceSummary,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategies", businessId] });
    },
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    genMutation.mutate();
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Strategy Planner</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Convert business objectives and monthly budgets into structured channel, funnel, and calendar plans.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 grid grid-cols-1 md:grid-cols-4 gap-3"
      >
        <select
          value={objective}
          onChange={(e) => setObjective(e.target.value)}
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        >
          <option value="sales" className="bg-slate-900">Product Sales</option>
          <option value="leads" className="bg-slate-900">Lead Generation</option>
          <option value="traffic" className="bg-slate-900">Website Traffic</option>
          <option value="awareness" className="bg-slate-900">Brand Awareness</option>
        </select>
        <input
          type="number"
          min={1}
          value={monthlyBudget}
          onChange={(e) => setMonthlyBudget(Number(e.target.value))}
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          placeholder="Monthly Budget"
        />
        <input
          value={audienceSummary}
          onChange={(e) => setAudienceSummary(e.target.value)}
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          placeholder="Target Audience"
        />
        <button
          type="submit"
          disabled={genMutation.isPending}
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
        >
          <Compass className="h-4 w-4" />
          {genMutation.isPending ? "Planning..." : "Generate Plan"}
        </button>
      </form>

      <div className="space-y-4">
        {strategies.map((s) => (
          <div
            key={s.id}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4"
          >
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-base">{s.title}</h2>
              <span className="text-xs font-semibold text-indigo-400">
                Budget: ₹{s.monthly_budget.toLocaleString()} / month
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
              {s.channel_allocation.map((ch) => (
                <div key={ch.channel} className="rounded-lg bg-slate-50 dark:bg-slate-950/50 p-3">
                  <div className="font-semibold">{ch.channel}</div>
                  <div className="text-slate-400 mt-1">
                    {ch.share_pct}% · ₹{ch.budget.toLocaleString()}
                  </div>
                </div>
              ))}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-4 gap-2 text-xs">
              {s.campaign_calendar.map((wk) => (
                <div key={wk.week} className="rounded-lg border border-slate-200 dark:border-slate-800 p-2.5">
                  <div className="font-semibold text-indigo-400">Week {wk.week}</div>
                  <div className="text-slate-400 mt-1">{wk.focus}</div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
