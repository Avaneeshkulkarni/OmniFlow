import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Scale, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function CompetitorsPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [name, setName] = useState("");
  const [websiteUrl, setWebsiteUrl] = useState("");
  const [positioning, setPositioning] = useState("");

  const { data: competitors = [] } = useQuery({
    queryKey: ["competitors", businessId],
    queryFn: () => api.listCompetitors(businessId!),
    enabled: Boolean(businessId),
  });

  const addMutation = useMutation({
    mutationFn: () =>
      api.createCompetitor(businessId!, {
        name,
        website_url: websiteUrl || undefined,
        positioning,
        source_url: websiteUrl || undefined,
      }),
    onSuccess: () => {
      setName("");
      setWebsiteUrl("");
      setPositioning("");
      queryClient.invalidateQueries({ queryKey: ["competitors", businessId] });
    },
  });

  const compareMutation = useMutation({
    mutationFn: () => api.compareCompetitors(businessId!),
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  function handleAdd(e: FormEvent) {
    e.preventDefault();
    addMutation.mutate();
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Competitor Intelligence</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Track competitor positioning and run AI-powered competitive comparisons.
          </p>
        </div>
        <button
          type="button"
          onClick={() => compareMutation.mutate()}
          disabled={compareMutation.isPending}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
        >
          <Scale className="h-4 w-4" />
          {compareMutation.isPending ? "Comparing..." : "Run Competitor Comparison"}
        </button>
      </div>

      {compareMutation.data && (
        <div className="rounded-xl border border-indigo-500/30 bg-white dark:bg-slate-900/80 p-5 space-y-4">
          <div>
            <h2 className="text-sm font-semibold text-indigo-400">
              Competitive Comparison — {compareMutation.data.business_name}
            </h2>
            <p className="text-xs text-slate-300 mt-1 whitespace-pre-line">
              {compareMutation.data.summary}
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 pr-3">Competitor</th>
                  <th className="py-2 pr-3">Their Strength</th>
                  <th className="py-2 pr-3">Their Weakness</th>
                  <th className="py-2 pr-3">Positioning Gap</th>
                  <th className="py-2">Winning Angle for You</th>
                </tr>
              </thead>
              <tbody>
                {compareMutation.data.comparisons.map((row, idx) => (
                  <tr key={idx} className="border-b border-slate-800/60 align-top">
                    <td className="py-2.5 pr-3 font-semibold text-slate-200">{row.competitor}</td>
                    <td className="py-2.5 pr-3 text-slate-300">{row.their_strength}</td>
                    <td className="py-2.5 pr-3 text-slate-300">{row.their_weakness}</td>
                    <td className="py-2.5 pr-3 text-slate-300">{row.positioning_gap}</td>
                    <td className="py-2.5 text-emerald-400 font-medium">{row.winning_angle}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <form
        onSubmit={handleAdd}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-3"
      >
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <input
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Competitor Name"
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <input
            value={websiteUrl}
            onChange={(e) => setWebsiteUrl(e.target.value)}
            placeholder="Public Website / Source URL"
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
        </div>
        <textarea
          required
          rows={2}
          value={positioning}
          onChange={(e) => setPositioning(e.target.value)}
          placeholder="Observed positioning & messaging..."
          className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <button
          type="submit"
          disabled={addMutation.isPending}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 px-4 py-2 text-sm font-medium text-white"
        >
          <Sparkles className="h-4 w-4" />
          Add Competitor Profile
        </button>
      </form>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {competitors.map((c) => (
          <div
            key={c.id}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-2 text-xs"
          >
            <div className="text-sm font-semibold">{c.name}</div>
            {c.website_url && <div className="text-indigo-400 truncate">{c.website_url}</div>}
            <p className="text-slate-300">{c.positioning}</p>
            <div className="text-slate-500">
              Researched: {new Date(c.researched_at).toLocaleString()}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
