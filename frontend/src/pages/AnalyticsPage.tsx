import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BarChart3, CheckCircle2, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function AnalyticsPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const { data: analytics } = useQuery({
    queryKey: ["analytics", businessId, startDate, endDate],
    queryFn: () => api.getAnalytics(businessId!, startDate || undefined, endDate || undefined),
    enabled: Boolean(businessId),
  });

  const { data: optimizations = [] } = useQuery({
    queryKey: ["optimizations", businessId],
    queryFn: () => api.listOptimizations(businessId!),
    enabled: Boolean(businessId),
  });

  const analyzeMutation = useMutation({
    mutationFn: () => api.analyzeOptimizations(businessId!),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["optimizations", businessId] }),
  });

  const applyMutation = useMutation({
    mutationFn: (recId: string) => api.applyOptimization(businessId!, recId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["optimizations", businessId] }),
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Analytics & Optimization</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            {analytics?.attribution_note}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="rounded-lg border border-slate-700 bg-transparent px-2.5 py-1.5 text-xs"
          />
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="rounded-lg border border-slate-700 bg-transparent px-2.5 py-1.5 text-xs"
          />
          <button
            type="button"
            onClick={() => analyzeMutation.mutate()}
            disabled={analyzeMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
          >
            <Sparkles className="h-4 w-4" />
            Run Optimization Analysis
          </button>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
        <h2 className="text-sm font-semibold flex items-center gap-2 mb-3">
          <BarChart3 className="h-4 w-4 text-indigo-400" /> Channel Performance
        </h2>
        {!analytics || analytics.channels.length === 0 ? (
          <p className="text-xs text-slate-500">
            No channel metrics recorded yet. Sync campaign insights from Campaign Manager to populate.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2 pr-4">Channel</th>
                  <th className="py-2 pr-4">Spend</th>
                  <th className="py-2 pr-4">Clicks</th>
                  <th className="py-2 pr-4">CTR</th>
                  <th className="py-2 pr-4">Conv.</th>
                  <th className="py-2 pr-4">Platform ROAS</th>
                  <th className="py-2">Verified ROAS</th>
                </tr>
              </thead>
              <tbody>
                {analytics.channels.map((c) => (
                  <tr key={c.channel} className="border-b border-slate-800/60">
                    <td className="py-2 pr-4 uppercase font-semibold">{c.channel}</td>
                    <td className="py-2 pr-4">₹{c.spend.toLocaleString()}</td>
                    <td className="py-2 pr-4">{c.clicks}</td>
                    <td className="py-2 pr-4">{c.ctr}%</td>
                    <td className="py-2 pr-4">{c.conversions}</td>
                    <td className="py-2 pr-4">{c.roas_platform}x</td>
                    <td className="py-2">{c.roas_verified}x</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="space-y-3">
        <h2 className="text-sm font-semibold">Optimization Proposals</h2>
        {optimizations.map((opt) => (
          <div
            key={opt.id}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-2 text-xs"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="text-sm font-semibold">{opt.title}</span>
              <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-400">
                Confidence: {Math.round(opt.confidence_score * 100)}% · {opt.status}
              </span>
            </div>
            <div><strong className="text-slate-300">What happened:</strong> {opt.what_happened}</div>
            <div><strong className="text-slate-300">Why:</strong> {opt.why_it_happened}</div>
            <div><strong className="text-slate-300">Proposed action:</strong> {opt.proposed_action}</div>
            <div><strong className="text-slate-300">Expected outcome:</strong> {opt.expected_outcome}</div>
            <div><strong className="text-slate-300">Risks:</strong> {opt.risks}</div>
            {opt.status === "pending" && (
              <button
                type="button"
                onClick={() => applyMutation.mutate(opt.id)}
                className="mt-2 inline-flex items-center gap-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 px-3 py-1.5 text-xs font-medium text-white"
              >
                <CheckCircle2 className="h-3.5 w-3.5" /> Mark Applied
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
