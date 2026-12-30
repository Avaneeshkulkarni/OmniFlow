import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function SettingsPage() {
  const queryClient = useQueryClient();
  const { activeBusinessId, setActiveBusinessId } = useAppStore();

  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });

  const selectedBiz = businesses.find((b) => b.id === activeBusinessId) || businesses[0];

  const [bizName, setBizName] = useState("");
  const [industry, setIndustry] = useState("Ecommerce");
  const [website, setWebsite] = useState("");
  const [autonomy, setAutonomy] = useState("approval");

  const [companyName, setCompanyName] = useState("");
  const [brandTone, setBrandTone] = useState("modern, trustworthy");
  const [colors, setColors] = useState("#0F172A, #6366F1");
  const [brandWebsite, setBrandWebsite] = useState("");
  const [brandPhone, setBrandPhone] = useState("");
  const [brandEmail, setBrandEmail] = useState("");
  const [maxDaily, setMaxDaily] = useState(2000);
  const [maxMonthly, setMaxMonthly] = useState(50000);

  const budgetMutation = useMutation({
    mutationFn: (businessId: string) =>
      api.updateBudgetConstraints(businessId, {
        max_daily_budget: maxDaily,
        max_monthly_budget: maxMonthly,
        max_campaign_spend: Math.round(maxMonthly * 0.5),
        max_budget_increase_pct: 25,
        require_approval_above: Math.round(maxDaily * 0.8),
        allowed_objectives: ["sales", "leads", "traffic", "awareness"],
      }),
  });

  const createBizMutation = useMutation({
    mutationFn: api.createBusiness,
    onSuccess: (created) => {
      setActiveBusinessId(created.id);
      queryClient.invalidateQueries({ queryKey: ["businesses"] });
      setBizName("");
    },
  });

  const brandMutation = useMutation({
    mutationFn: (payload: { businessId: string }) =>
      api.upsertBrandIdentity(payload.businessId, {
        company_name: companyName || selectedBiz?.name || "Brand",
        brand_colors: colors.split(",").map((c) => c.trim()).filter(Boolean),
        fonts: ["Inter"],
        website: brandWebsite || selectedBiz?.website_url || undefined,
        contact_info: {
          ...(brandPhone ? { phone: brandPhone } : {}),
          ...(brandEmail ? { email: brandEmail } : {}),
        },
        products: [],
        services: [],
        brand_tone: brandTone,
        preferred_creative_styles: ["minimal"],
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  const emergencyMutation = useMutation({
    mutationFn: ({ id, active }: { id: string; active: boolean }) => api.toggleEmergencyStop(id, active),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["businesses"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    },
  });

  function handleCreateBusiness(e: FormEvent) {
    e.preventDefault();
    createBizMutation.mutate({
      name: bizName,
      industry,
      business_type: "ecommerce",
      website_url: website || undefined,
      currency: "INR",
      autonomy_mode: autonomy,
    });
  }

  return (
    <div className="space-y-8 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Workspace & Governance Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Onboard businesses, configure Brand Identity Profiles, and manage Emergency Stop controls.
        </p>
      </div>

      {businesses.length > 0 && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-3">
          <h2 className="text-sm font-semibold">Active Business Workspace</h2>
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedBiz?.id || ""}
              onChange={(e) => setActiveBusinessId(e.target.value)}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            >
              {businesses.map((b) => (
                <option key={b.id} value={b.id} className="bg-slate-900">
                  {b.name} ({b.industry}) — {b.autonomy_mode}
                </option>
              ))}
            </select>

            {selectedBiz && (
              <button
                type="button"
                onClick={() =>
                  emergencyMutation.mutate({
                    id: selectedBiz.id,
                    active: !selectedBiz.emergency_stop,
                  })
                }
                className={`px-3 py-2 rounded-lg text-xs font-semibold text-white ${
                  selectedBiz.emergency_stop ? "bg-emerald-600" : "bg-rose-600"
                }`}
              >
                {selectedBiz.emergency_stop ? "Clear Emergency Stop" : "Trigger Emergency Stop"}
              </button>
            )}
          </div>
        </div>
      )}

      <form
        onSubmit={handleCreateBusiness}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4"
      >
        <h2 className="text-sm font-semibold">Create New Business Workspace</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <input
            required
            value={bizName}
            onChange={(e) => setBizName(e.target.value)}
            placeholder="Business Name (e.g. UrbanThread Clothing)"
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <input
            required
            value={industry}
            onChange={(e) => setIndustry(e.target.value)}
            placeholder="Industry"
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <input
            value={website}
            onChange={(e) => setWebsite(e.target.value)}
            placeholder="Website URL (optional)"
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <select
            value={autonomy}
            onChange={(e) => setAutonomy(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          >
            <option value="advisory" className="bg-slate-900">Advisory Mode</option>
            <option value="approval" className="bg-slate-900">Approval Mode</option>
            <option value="autonomous" className="bg-slate-900">Autonomous Mode</option>
          </select>
        </div>
        <button
          type="submit"
          disabled={createBizMutation.isPending}
          className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
        >
          {createBizMutation.isPending ? "Creating..." : "Create Business"}
        </button>
      </form>

      {selectedBiz && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4">
          <h2 className="text-sm font-semibold">Brand Identity Profile ({selectedBiz.name})</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <input
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder={`Company Name (default: ${selectedBiz.name})`}
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
            <input
              value={brandTone}
              onChange={(e) => setBrandTone(e.target.value)}
              placeholder="Brand Tone"
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
            <input
              value={colors}
              onChange={(e) => setColors(e.target.value)}
              placeholder="Brand Colors (comma-separated hex)"
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm md:col-span-2"
            />
            <input
              value={brandWebsite}
              onChange={(e) => setBrandWebsite(e.target.value)}
              placeholder="Company Website (e.g. https://yourbrand.com)"
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm md:col-span-2"
            />
            <input
              value={brandPhone}
              onChange={(e) => setBrandPhone(e.target.value)}
              placeholder="Contact Phone (shown on posters)"
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
            <input
              value={brandEmail}
              onChange={(e) => setBrandEmail(e.target.value)}
              placeholder="Contact Email (shown on posters)"
              className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </div>
          <button
            type="button"
            onClick={() => brandMutation.mutate({ businessId: selectedBiz.id })}
            disabled={brandMutation.isPending}
            className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
          >
            {brandMutation.isPending ? "Saving..." : "Save Brand Identity"}
          </button>
          {brandMutation.isSuccess && (
            <p className="text-xs text-emerald-400">Brand identity saved and audited.</p>
          )}
        </div>
      )}

      {selectedBiz && (
        <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4">
          <h2 className="text-sm font-semibold">Budget &amp; Safety Constraints ({selectedBiz.name})</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <label className="space-y-1">
              <span className="text-slate-400">Max Daily Budget ({selectedBiz.currency})</span>
              <input
                type="number"
                min={100}
                value={maxDaily}
                onChange={(e) => setMaxDaily(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Max Monthly Budget ({selectedBiz.currency})</span>
              <input
                type="number"
                min={1000}
                value={maxMonthly}
                onChange={(e) => setMaxMonthly(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
              />
            </label>
          </div>
          <button
            type="button"
            onClick={() => budgetMutation.mutate(selectedBiz.id)}
            disabled={budgetMutation.isPending}
            className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-2 text-sm font-medium text-white"
          >
            {budgetMutation.isPending ? "Saving..." : "Save Budget Constraints"}
          </button>
          {budgetMutation.isSuccess && (
            <p className="text-xs text-emerald-400">Budget constraints updated and audited.</p>
          )}
        </div>
      )}
    </div>
  );
}
