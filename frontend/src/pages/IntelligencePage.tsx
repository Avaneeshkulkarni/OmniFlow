import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Radar, Users } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

function cleanLines(raw: string): string[] {
  const stripped = raw
    .replace(/[*#`]/g, "")
    .replace(/\s+([•\-]\s+)/g, "\n")
    .trim();
  return stripped
    .split(/\n+/)
    .map((l) => l.replace(/^[-•]\s*/, "").trim())
    .filter(Boolean);
}

export function IntelligencePage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [focusArea, setFocusArea] = useState("Q1 growth opportunities & audience positioning");

  const { data: reports = [] } = useQuery({
    queryKey: ["intelligence", businessId],
    queryFn: () => api.listIntelligence(businessId!),
    enabled: Boolean(businessId),
  });

  const { data: audiences = [] } = useQuery({
    queryKey: ["audiences", businessId],
    queryFn: () => api.listAudiences(businessId!),
    enabled: Boolean(businessId),
  });

  const genMutation = useMutation({
    mutationFn: () => api.generateIntelligence(businessId!, focusArea),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["intelligence", businessId] });
      queryClient.invalidateQueries({ queryKey: ["audiences", businessId] });
    },
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  function handleGenerate(e: FormEvent) {
    e.preventDefault();
    genMutation.mutate();
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Marketing Intelligence</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Market research, SWOT analysis, audience personas, and traceable sources.
        </p>
      </div>

      <form
        onSubmit={handleGenerate}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 flex flex-wrap gap-3"
      >
        <input
          required
          value={focusArea}
          onChange={(e) => setFocusArea(e.target.value)}
          placeholder="Focus area for intelligence report..."
          className="flex-1 min-w-[240px] rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={genMutation.isPending}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
        >
          <Radar className="h-4 w-4" />
          {genMutation.isPending ? "Researching..." : "Generate Intelligence"}
        </button>
      </form>

      {audiences.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-sm font-semibold flex items-center gap-2">
            <Users className="h-4 w-4 text-indigo-400" /> Audience Personas
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {audiences.map((seg) => (
              <div
                key={seg.id}
                className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 text-xs space-y-2"
              >
                <div className="text-sm font-semibold">{seg.name}</div>
                <div className="text-slate-400">{seg.demographics}</div>
                <div>
                  <span className="text-slate-400">Pain points:</span> {seg.pain_points.join(", ")}
                </div>
                <div>
                  <span className="text-slate-400">Channels:</span>{" "}
                  {seg.recommended_channels.join(", ")}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="space-y-4">
        {reports.map((rep) => (
          <div
            key={rep.id}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-3"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="font-semibold text-base">{rep.title}</h3>
              <div className="flex items-center gap-2 text-xs">
                <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-400 font-semibold">
                  Opportunity Score: {rep.opportunity_score}/100
                </span>
                {rep.is_simulated && (
                  <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-400">
                    Simulated LLM
                  </span>
                )}
              </div>
            </div>
            <div className="space-y-1.5 text-sm leading-relaxed text-slate-300">
              {cleanLines(rep.market_summary).map((line, i) => (
                <p key={i}>{line}</p>
              ))}
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
              {Object.entries(rep.swot_analysis).map(([k, items]) => (
                <div key={k} className="rounded-lg bg-slate-50 dark:bg-slate-950/50 p-3">
                  <div className="uppercase font-semibold text-slate-400 mb-1">{k}</div>
                  <ul className="list-disc list-inside space-y-1">
                    {items.map((item) => (
                      <li key={item}>{cleanLines(item).join(" ")}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
