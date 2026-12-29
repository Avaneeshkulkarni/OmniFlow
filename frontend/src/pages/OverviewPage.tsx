import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { AlertCircle, ArrowUpRight, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function OverviewPage() {
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);

  const { data: businesses } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });

  const businessId = activeBusinessId || businesses?.[0]?.id || null;

  const { data: summary, isLoading } = useQuery({
    queryKey: ["dashboard", businessId],
    queryFn: () => api.getDashboard(businessId!),
    enabled: Boolean(businessId),
  });

  if (!businessId) {
    return (
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-8 text-center max-w-xl mx-auto mt-10">
        <h2 className="text-lg font-semibold">Welcome to OmniFlow (MetaOS)</h2>
        <p className="text-sm text-slate-500 dark:text-slate-400 mt-2">
          Create your first Business Workspace and Brand Identity Profile to activate the autonomous marketing control room.
        </p>
        <Link
          to="/settings"
          className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500"
        >
          Onboard Business <ArrowUpRight className="h-4 w-4" />
        </Link>
      </div>
    );
  }

  if (isLoading || !summary) {
    return <div className="text-sm text-slate-400">Loading control room metrics...</div>;
  }

  const kpis = [
    { label: "Total Spend", value: `₹${summary.total_spend.toLocaleString()}` },
    { label: "Impressions", value: summary.impressions.toLocaleString() },
    { label: "Clicks", value: summary.clicks.toLocaleString() },
    { label: "Conversions", value: summary.conversions.toLocaleString() },
    { label: "CTR", value: `${summary.ctr}%` },
    { label: "CPC", value: `₹${summary.cpc}` },
    { label: "CPA", value: `₹${summary.cpa}` },
    { label: "ROAS", value: `${summary.roas}x` },
  ];

  const chartData = [
    { name: "Spend", value: summary.total_spend },
    { name: "Clicks", value: summary.clicks },
    { name: "Conversions", value: summary.conversions },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Control Room Overview</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Mode: <span className="uppercase font-semibold">{summary.autonomy_mode}</span> · Active Campaigns:{" "}
            {summary.active_campaigns} · Pending Approvals: {summary.pending_approvals}
          </p>
        </div>
        <div
          className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-medium ${
            summary.is_data_simulated
              ? "bg-amber-500/15 text-amber-400 border border-amber-500/30"
              : "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
          }`}
        >
          {summary.is_data_simulated ? <AlertCircle className="h-3.5 w-3.5" /> : <ShieldCheck className="h-3.5 w-3.5" />}
          {summary.data_notice}
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {kpis.map((kpi, idx) => (
          <motion.div
            key={kpi.label}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: idx * 0.03 }}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4"
          >
            <div className="text-xs text-slate-500 dark:text-slate-400">{kpi.label}</div>
            <div className="text-xl font-bold mt-1">{kpi.value}</div>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
          <h2 className="text-sm font-semibold mb-4">Performance Snapshot</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip />
                <Bar dataKey="value" fill="#6366f1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4">
          <h2 className="text-sm font-semibold mb-3">Recent Audit Trail</h2>
          {summary.recent_audit_actions.length === 0 ? (
            <p className="text-xs text-slate-500">No audit events recorded yet.</p>
          ) : (
            <ul className="space-y-2 text-xs">
              {summary.recent_audit_actions.map((item) => (
                <li
                  key={item.id}
                  className="p-2 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200/70 dark:border-slate-800"
                >
                  <div className="font-medium">{item.action}</div>
                  <div className="text-slate-500 mt-0.5">
                    {item.actor_type} · {new Date(item.created_at).toLocaleString()}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
