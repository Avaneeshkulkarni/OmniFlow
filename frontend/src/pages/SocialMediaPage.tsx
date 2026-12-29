import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Calendar, Send } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function SocialMediaPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const { data: posts = [] } = useQuery({
    queryKey: ["social-posts", businessId],
    queryFn: () => api.listSocialPosts(businessId!),
    enabled: Boolean(businessId),
  });

  const { data: calendar = [] } = useQuery({
    queryKey: ["calendar", businessId],
    queryFn: () => api.getCalendar(businessId!),
    enabled: Boolean(businessId),
  });

  const publishMutation = useMutation({
    mutationFn: (postId: string) => api.publishSocialPost(businessId!, postId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["social-posts", businessId] });
    },
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Social Media & Event Calendar</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage platform drafts, publish via unified adapters, and plan around upcoming festivals & events.
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-3">
        <h2 className="text-sm font-semibold flex items-center gap-2">
          <Calendar className="h-4 w-4 text-indigo-400" /> Festival & Event Calendar
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          {calendar.map((ev) => (
            <div key={ev.id} className="rounded-lg bg-slate-50 dark:bg-slate-950/50 p-3">
              <div className="font-semibold">{ev.name}</div>
              <div className="text-indigo-400 mt-0.5">{ev.event_date}</div>
              <div className="text-slate-400 mt-1">{ev.relevance_note}</div>
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-3">
        <h2 className="text-sm font-semibold">Social Posts</h2>
        {posts.length === 0 ? (
          <p className="text-xs text-slate-500">
            No social posts yet. Generate a creative in Creative Studio and click "Send to Drafts".
          </p>
        ) : (
          posts.map((post) => (
            <div
              key={post.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 flex flex-wrap items-center justify-between gap-3"
            >
              <div className="space-y-1 max-w-2xl">
                <div className="flex items-center gap-2 text-xs">
                  <span className="uppercase font-semibold text-indigo-400">{post.platform}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">{post.status}</span>
                </div>
                <p className="text-xs text-slate-300">{post.caption}</p>
              </div>
              {post.status === "draft" && (
                <button
                  type="button"
                  onClick={() => publishMutation.mutate(post.id)}
                  disabled={publishMutation.isPending}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-1.5 text-xs font-medium text-white"
                >
                  <Send className="h-3.5 w-3.5" /> Publish
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
