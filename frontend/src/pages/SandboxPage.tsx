import { useMutation, useQuery } from "@tanstack/react-query";
import { Activity, AlertCircle } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function SandboxPage() {
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const simMutation = useMutation({
    mutationFn: () =>
      api.simulateSandbox(businessId!, [
        { name: "Strategy A: ₹1,000/day single campaign", daily_budget: 1000, campaigns_count: 1, days: 30 },
        { name: "Strategy B: ₹500/day across 2 campaigns", daily_budget: 1000, campaigns_count: 2, days: 30 },
        { name: "Strategy C: Controlled ₹750/day experiment", daily_budget: 750, campaigns_count: 2, days: 30 },
      ]),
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
            Compare budget & campaign structure scenarios with uncertainty intervals before launching.
          </p>
        </div>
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
                <div className="text-slate-400">30-Day Spend: ₹{sc.total_budget.toLocaleString()}</div>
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
