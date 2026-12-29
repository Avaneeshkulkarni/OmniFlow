import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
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

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  function handleAdd(e: FormEvent) {
    e.preventDefault();
    addMutation.mutate();
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Competitor Intelligence</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Track verified competitor positioning, messaging, and public source links.
        </p>
      </div>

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
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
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
