import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Brain, Search } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function MemoryPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [search, setSearch] = useState("");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [memoryType, setMemoryType] = useState("insight");
  const [outcomeStatus, setOutcomeStatus] = useState("positive");

  const { data: memories = [] } = useQuery({
    queryKey: ["memories", businessId, search],
    queryFn: () => api.listMemories(businessId!, search || undefined),
    enabled: Boolean(businessId),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      api.createMemory(businessId!, {
        memory_type: memoryType,
        title,
        content,
        tags: [],
        outcome_status: outcomeStatus,
      }),
    onSuccess: () => {
      setTitle("");
      setContent("");
      queryClient.invalidateQueries({ queryKey: ["memories", businessId] });
    },
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  function handleAdd(e: FormEvent) {
    e.preventDefault();
    createMutation.mutate();
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Marketing Memory</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Persistent organizational knowledge: what worked, what failed, and strategic learnings.
        </p>
      </div>

      <div className="flex items-center gap-2 rounded-lg border border-slate-300 dark:border-slate-700 px-3 py-2">
        <Search className="h-4 w-4 text-slate-400" />
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search marketing memory..."
          className="w-full bg-transparent text-sm outline-none"
        />
      </div>

      <form
        onSubmit={handleAdd}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-3"
      >
        <h2 className="text-sm font-semibold">Record New Learning</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <input
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Title (e.g. Carousel ads outperformed static)"
            className="md:col-span-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <select
            value={outcomeStatus}
            onChange={(e) => setOutcomeStatus(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          >
            <option value="positive" className="bg-slate-900">positive</option>
            <option value="negative" className="bg-slate-900">negative</option>
            <option value="neutral" className="bg-slate-900">neutral</option>
          </select>
        </div>
        <textarea
          required
          rows={2}
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="Evidence, context, and takeaway..."
          className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <div className="flex items-center justify-between">
          <select
            value={memoryType}
            onChange={(e) => setMemoryType(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-1.5 text-xs"
          >
            <option value="insight" className="bg-slate-900">insight</option>
            <option value="campaign_outcome" className="bg-slate-900">campaign_outcome</option>
            <option value="experiment" className="bg-slate-900">experiment</option>
            <option value="preference" className="bg-slate-900">preference</option>
          </select>
          <button
            type="submit"
            disabled={createMutation.isPending}
            className="rounded-lg bg-indigo-600 hover:bg-indigo-500 px-4 py-1.5 text-xs font-medium text-white"
          >
            Save Memory
          </button>
        </div>
      </form>

      <div className="space-y-3">
        {memories.map((m) => (
          <div
            key={m.id}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4"
          >
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-semibold text-sm">
                <Brain className="h-4 w-4 text-indigo-400" />
                {m.title}
              </div>
              <span className="text-[11px] uppercase px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                {m.memory_type} · {m.outcome_status}
              </span>
            </div>
            <p className="text-xs text-slate-400 mt-2">{m.content}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
