import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Megaphone, Pause, Play, RefreshCw } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function CampaignsPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [name, setName] = useState("");
  const [objective, setObjective] = useState("sales");
  const [dailyBudget, setDailyBudget] = useState(1000);
  const [error, setError] = useState<string | null>(null);

  const { data: campaigns = [] } = useQuery({
    queryKey: ["campaigns", businessId],
    queryFn: () => api.listCampaigns(businessId!),
    enabled: Boolean(businessId),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      api.createCampaign(businessId!, {
        name,
        objective,
        daily_budget: dailyBudget,
        provider: "meta",
      }),
    onSuccess: () => {
      setName("");
      setError(null);
      queryClient.invalidateQueries({ queryKey: ["campaigns", businessId] });
      queryClient.invalidateQueries({ queryKey: ["dashboard", businessId] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const pauseMutation = useMutation({
    mutationFn: (id: string) => api.pauseCampaign(businessId!, id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["campaigns", businessId] }),
  });

  const resumeMutation = useMutation({
    mutationFn: (id: string) => api.resumeCampaign(businessId!, id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["campaigns", businessId] }),
    onError: (err: Error) => setError(err.message),
  });

  const syncMutation = useMutation({
    mutationFn: (id: string) => api.syncCampaignInsights(businessId!, id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["dashboard", businessId] }),
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  function handleCreate(e: FormEvent) {
    e.preventDefault();
    createMutation.mutate();
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Campaign Manager</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Create, pause, resume, and sync campaign insights through Safety & Governance controls.
        </p>
      </div>

      <form
        onSubmit={handleCreate}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 grid grid-cols-1 md:grid-cols-4 gap-3"
      >
        <input
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Campaign Name"
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <select
          value={objective}
          onChange={(e) => setObjective(e.target.value)}
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        >
          <option value="sales" className="bg-slate-900">sales</option>
          <option value="leads" className="bg-slate-900">leads</option>
          <option value="traffic" className="bg-slate-900">traffic</option>
          <option value="awareness" className="bg-slate-900">awareness</option>
        </select>
        <input
          type="number"
          min={1}
          value={dailyBudget}
          onChange={(e) => setDailyBudget(Number(e.target.value))}
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          placeholder="Daily Budget"
        />
        <button
          type="submit"
          disabled={createMutation.isPending}
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
        >
          <Megaphone className="h-4 w-4" />
          Launch Campaign
        </button>
      </form>

      {error && <p className="text-xs text-rose-400">{error}</p>}

      <div className="space-y-3">
        {campaigns.map((c) => (
          <div
            key={c.id}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 flex flex-wrap items-center justify-between gap-3"
          >
            <div>
              <div className="flex items-center gap-2">
                <span className="font-semibold text-sm">{c.name}</span>
                <span className="text-[11px] uppercase px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-400">
                  {c.status}
                </span>
                {c.is_simulated && (
                  <span className="text-[11px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-400">
                    Simulated
                  </span>
                )}
              </div>
              <div className="text-xs text-slate-400 mt-1">
                {c.provider.toUpperCase()} · Objective: {c.objective} · Daily Budget: ₹{c.daily_budget}
              </div>
            </div>
            <div className="flex items-center gap-2">
              {c.status === "active" ? (
                <button
                  type="button"
                  onClick={() => pauseMutation.mutate(c.id)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs hover:bg-slate-800"
                >
                  <Pause className="h-3.5 w-3.5" /> Pause
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => resumeMutation.mutate(c.id)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs hover:bg-slate-800"
                >
                  <Play className="h-3.5 w-3.5" /> Resume
                </button>
              )}
              <button
                type="button"
                onClick={() => syncMutation.mutate(c.id)}
                className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2.5 py-1.5 text-xs hover:bg-slate-700"
              >
                <RefreshCw className="h-3.5 w-3.5" /> Sync Insights
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
