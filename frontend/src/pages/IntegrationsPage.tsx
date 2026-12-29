import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, Plug } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function IntegrationsPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const { data: accounts = [] } = useQuery({
    queryKey: ["integrations", businessId],
    queryFn: () => api.listIntegrations(businessId!),
    enabled: Boolean(businessId),
  });

  const { data: oauth } = useQuery({
    queryKey: ["meta-oauth", businessId],
    queryFn: () => api.getMetaOAuthStatus(businessId!),
    enabled: Boolean(businessId),
  });

  const demoMutation = useMutation({
    mutationFn: () => api.connectDemoMeta(businessId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["integrations", businessId] });
    },
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Integrations</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Connect advertising and social platforms with encrypted OAuth credentials or use Demo Mode.
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-semibold text-base flex items-center gap-2">
              <Plug className="h-4 w-4 text-indigo-400" /> Meta Marketing API
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              {oauth?.configured
                ? "Meta App credentials configured. Ready for OAuth connection."
                : `Live OAuth requires environment variables: ${oauth?.required_env_vars.join(", ") || "META_APP_ID, META_APP_SECRET"}`}
            </p>
          </div>
          <div className="flex gap-2">
            {oauth?.configured && oauth.oauth_url && (
              <a
                href={oauth.oauth_url}
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-medium text-white"
              >
                Connect Live Meta <ExternalLink className="h-3.5 w-3.5" />
              </a>
            )}
            <button
              type="button"
              onClick={() => demoMutation.mutate()}
              disabled={demoMutation.isPending}
              className="rounded-lg border border-amber-500/40 bg-amber-500/10 text-amber-300 px-3 py-2 text-xs font-medium hover:bg-amber-500/20"
            >
              Connect Demo Ad Account
            </button>
          </div>
        </div>
      </div>

      <div className="space-y-3">
        <h2 className="text-sm font-semibold">Connected Accounts</h2>
        {accounts.length === 0 ? (
          <p className="text-xs text-slate-500">No ad accounts connected yet.</p>
        ) : (
          accounts.map((acc) => (
            <div
              key={acc.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 flex items-center justify-between text-xs"
            >
              <div>
                <div className="font-semibold text-sm">{acc.account_name}</div>
                <div className="text-slate-400 mt-0.5">
                  {acc.provider.toUpperCase()} · {acc.external_account_id} · {acc.status}
                </div>
              </div>
              <span
                className={`px-2 py-0.5 rounded-full font-medium ${
                  acc.is_demo ? "bg-amber-500/15 text-amber-400" : "bg-emerald-500/15 text-emerald-400"
                }`}
              >
                {acc.is_demo ? "Demo Mode (Simulated)" : "Live Connected"}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
