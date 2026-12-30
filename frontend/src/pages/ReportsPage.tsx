import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { jsPDF } from "jspdf";
import { Download, FileText } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";
import type { MarketingReport } from "@/types/domain";

export function ReportsPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [reportType, setReportType] = useState<"daily" | "weekly" | "monthly">("weekly");

  const { data: reports = [] } = useQuery({
    queryKey: ["reports", businessId],
    queryFn: () => api.listReports(businessId!),
    enabled: Boolean(businessId),
  });

  const genMutation = useMutation({
    mutationFn: () => api.generateReport(businessId!, reportType),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["reports", businessId] });
    },
  });

  function downloadCsv(rep: MarketingReport) {
    const headers = Object.keys(rep.metrics_snapshot).join(",");
    const values = Object.values(rep.metrics_snapshot).join(",");
    const csv = `Title,Report Type,Summary\n"${rep.title}","${rep.report_type}","${rep.summary}"\n\n${headers}\n${values}\n`;
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${rep.report_type}_report.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function downloadPdf(rep: MarketingReport) {
    const doc = new jsPDF();
    doc.setFontSize(16);
    doc.text(rep.title, 14, 20);
    doc.setFontSize(11);
    doc.text(rep.summary, 14, 32, { maxWidth: 180 });
    let y = 50;
    doc.setFontSize(10);
    for (const [k, v] of Object.entries(rep.metrics_snapshot)) {
      doc.text(`${k}: ${v}`, 14, y);
      y += 7;
    }
    y += 6;
    doc.text("Recommendations:", 14, y);
    y += 7;
    for (const r of rep.recommendations) {
      doc.text(`- ${r}`, 14, y, { maxWidth: 180 });
      y += 8;
    }
    doc.save(`${rep.report_type}_report.pdf`);
  }

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Marketing Reports</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Automated daily, weekly, and monthly summaries with PDF &amp; CSV export.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={reportType}
            onChange={(e) => setReportType(e.target.value as "daily" | "weekly" | "monthly")}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          >
            <option value="daily" className="bg-slate-900">Daily</option>
            <option value="weekly" className="bg-slate-900">Weekly</option>
            <option value="monthly" className="bg-slate-900">Monthly</option>
          </select>
          <button
            type="button"
            onClick={() => genMutation.mutate()}
            disabled={genMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
          >
            <FileText className="h-4 w-4" />
            Generate Report
          </button>
        </div>
      </div>

      <div className="space-y-4">
        {reports.map((rep) => (
          <div
            key={rep.id}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-2"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-semibold text-sm">{rep.title}</h2>
              <div className="flex items-center gap-2">
                {rep.is_simulated && (
                  <span className="text-[11px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-400">
                    No Live Metrics Yet
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => downloadCsv(rep)}
                  className="inline-flex items-center gap-1 rounded border border-slate-700 px-2.5 py-1 text-xs hover:bg-slate-800"
                >
                  <Download className="h-3 w-3" /> CSV
                </button>
                <button
                  type="button"
                  onClick={() => downloadPdf(rep)}
                  className="inline-flex items-center gap-1 rounded border border-slate-700 px-2.5 py-1 text-xs hover:bg-slate-800"
                >
                  <Download className="h-3 w-3" /> PDF
                </button>
              </div>
            </div>
            <p className="text-xs text-slate-300">{rep.summary}</p>
            <ul className="list-disc list-inside text-xs text-slate-400">
              {rep.recommendations.map((rec) => (
                <li key={rec}>{rec}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}
