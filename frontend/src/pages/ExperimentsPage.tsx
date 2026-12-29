import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { FlaskConical } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function ExperimentsPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [name, setName] = useState("Headline A/B Test");
  const [hypothesis, setHypothesis] = useState("Benefit-led headline improves click-to-purchase rate");

  const { data: experiments = [] } = useQuery({
    queryKey: ["experiments", businessId],
    queryFn: () => api.listExperiments(businessId!),
    enabled: Boolean(businessId),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      api.createExperiment(businessId!, {
        name,
        hypothesis,
        experiment_type: "ab_test",
        min_sample_size: 100,
        variants: [
          { name: "Control (A)", impressions: 4000, clicks: 200, conversions: 10, spend: 500 },
          { name: "Benefit Hook (B)", impressions: 4000, clicks: 220, conversions: 24, spend: 500 },
        ],
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["experiments", businessId] }),
  });

  const evalMutation = useMutation({
    mutationFn: (id: string) => api.evaluateExperiment(businessId!, id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["experiments", businessId] }),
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
        <h1 className="text-2xl font-bold tracking-tight">Experimentation Engine</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Hypothesis-driven A/B testing with two-proportion z-test significance and inconclusive protection.
        </p>
      </div>

      <form
        onSubmit={handleCreate}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-3"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <input
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Experiment Name"
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <input
            required
            value={hypothesis}
            onChange={(e) => setHypothesis(e.target.value)}
            placeholder="Hypothesis"
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
        </div>
        <button
          type="submit"
          disabled={createMutation.isPending}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
        >
          <FlaskConical className="h-4 w-4" /> Create A/B Experiment
        </button>
      </form>

      <div className="space-y-4">
        {experiments.map((exp) => (
          <div
            key={exp.id}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-semibold text-sm">{exp.name}</h2>
                <p className="text-xs text-slate-400">{exp.hypothesis}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-[11px] uppercase px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-400">
                  {exp.status} {exp.p_value !== null ? `(p=${exp.p_value})` : ""}
                </span>
                <button
                  type="button"
                  onClick={() => evalMutation.mutate(exp.id)}
                  className="rounded-lg bg-slate-800 hover:bg-slate-700 px-3 py-1.5 text-xs font-medium"
                >
                  Evaluate Significance
                </button>
              </div>
            </div>
            {exp.conclusion_note && <p className="text-xs text-emerald-400">{exp.conclusion_note}</p>}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              {exp.variants.map((v) => (
                <div key={v.id} className="rounded-lg bg-slate-50 dark:bg-slate-950/50 p-3">
                  <div className="font-semibold">
                    {v.name} {exp.winner_variant_id === v.id ? "🏆" : ""}
                  </div>
                  <div className="text-slate-400 mt-1">
                    Impr: {v.impressions} · Clicks: {v.clicks} · Conv: {v.conversions}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
