import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function AgentsPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const { data: agents = [] } = useQuery({
    queryKey: ["agents", businessId],
    queryFn: () => api.listAgents(businessId!),
    enabled: Boolean(businessId),
  });

  const toggleMutation = useMutation({
    mutationFn: ({ name, is_enabled }: { name: string; is_enabled: boolean }) =>
      api.updateAgentConfig(businessId!, name, is_enabled),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["agents", businessId] });
    },
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Agent Management</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Inspect responsibilities, tools, permissions, execution counts, and toggle individual agents.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {agents.map((agent) => (
          <div
            key={agent.name}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 flex flex-col justify-between space-y-4"
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2 font-semibold text-sm">
                  <Bot className="h-4 w-4 text-indigo-400" />
                  {agent.display_name}
                </div>
                <button
                  type="button"
                  onClick={() =>
                    toggleMutation.mutate({ name: agent.name, is_enabled: !agent.is_enabled })
                  }
                  className={`px-2.5 py-1 rounded-full text-[11px] font-medium ${
                    agent.is_enabled
                      ? "bg-emerald-500/15 text-emerald-400"
                      : "bg-slate-700 text-slate-300"
                  }`}
                >
                  {agent.is_enabled ? "Enabled" : "Disabled"}
                </button>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-2">{agent.description}</p>
            </div>

            <div className="space-y-2 text-xs">
              <div>
                <span className="text-slate-400">Tools:</span>{" "}
                <span className="font-mono text-[11px]">{agent.tools.join(", ")}</span>
              </div>
              <div>
                <span className="text-slate-400">Permissions:</span>{" "}
                <span className="font-mono text-[11px]">{agent.permissions.join(", ")}</span>
              </div>
              <div className="flex items-center justify-between pt-2 border-t border-slate-200 dark:border-slate-800 text-[11px] text-slate-400">
                <span>Success: {agent.successful_runs}</span>
                <span>Blocked/Failed: {agent.failed_runs}</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
