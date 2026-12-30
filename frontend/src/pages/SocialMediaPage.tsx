import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Calendar, Check, Edit3, Send, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

const SOCIAL_PLATFORMS = ["instagram", "facebook", "linkedin", "x"] as const;

export function SocialMediaPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [selectedPlatform, setSelectedPlatform] = useState<string>("instagram");
  const [topic, setTopic] = useState("");
  const [draftCaption, setDraftCaption] = useState("");
  const [draftHashtags, setDraftHashtags] = useState<string[]>([]);
  const [editingPostId, setEditingPostId] = useState<string | null>(null);
  const [editingCaption, setEditingCaption] = useState("");
  const [publishNotice, setPublishNotice] = useState<string | null>(null);

  const { data: integrations = [] } = useQuery({
    queryKey: ["integrations", businessId],
    queryFn: () => api.listIntegrations(businessId!),
    enabled: Boolean(businessId),
  });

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

  const captionMutation = useMutation({
    mutationFn: () =>
      api.generateSocialCaption(businessId!, {
        platform: selectedPlatform,
        topic: topic || "New product & brand update",
      }),
    onSuccess: (res) => {
      setDraftCaption(res.caption);
      setDraftHashtags(res.hashtags);
    },
  });

  const createDraftMutation = useMutation({
    mutationFn: () =>
      api.createSocialPost(businessId!, {
        platform: selectedPlatform,
        caption: draftCaption,
        hashtags: draftHashtags,
      }),
    onSuccess: () => {
      setDraftCaption("");
      setTopic("");
      queryClient.invalidateQueries({ queryKey: ["social-posts", businessId] });
    },
  });

  const updatePostMutation = useMutation({
    mutationFn: ({ postId, caption }: { postId: string; caption: string }) =>
      api.updateSocialPost(businessId!, postId, { caption }),
    onSuccess: () => {
      setEditingPostId(null);
      queryClient.invalidateQueries({ queryKey: ["social-posts", businessId] });
    },
  });

  const publishMutation = useMutation({
    mutationFn: (postId: string) => api.publishSocialPost(businessId!, postId),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["social-posts", businessId] });
      setPublishNotice(
        res.is_simulated
          ? `Published to ${res.platform} in Demo Mode (connect live social OAuth in Integrations for real posting).`
          : `Successfully published to ${res.platform}!`
      );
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
          Select your business channels, auto-generate editable captions, and publish or schedule posts.
        </p>
      </div>

      {/* Business Social Channels */}
      <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-3">
        <div className="text-sm font-semibold">Business Social Channels</div>
        <div className="flex flex-wrap gap-2">
          {SOCIAL_PLATFORMS.map((plat) => {
            const connected = integrations.some(
              (acc) => acc.provider === plat || (plat === "instagram" && acc.provider === "meta")
            );
            return (
              <button
                key={plat}
                type="button"
                onClick={() => setSelectedPlatform(plat)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border capitalize flex items-center gap-2 ${
                  selectedPlatform === plat
                    ? "border-indigo-500 bg-indigo-600/20 text-indigo-300"
                    : "border-slate-700 text-slate-300 hover:bg-slate-800"
                }`}
              >
                <span>{plat}</span>
                <span className={`text-[10px] ${connected ? "text-emerald-400" : "text-amber-400"}`}>
                  {connected ? "Connected" : "Demo"}
                </span>
              </button>
            );
          })}
        </div>

        {/* Auto-generate editable caption */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-2 pt-2">
          <input
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder={`What is this ${selectedPlatform} post about?`}
            className="md:col-span-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <button
            type="button"
            onClick={() => captionMutation.mutate()}
            disabled={captionMutation.isPending}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-2 text-sm font-medium text-white"
          >
            <Sparkles className="h-4 w-4" />
            {captionMutation.isPending ? "Generating..." : "Auto-Generate Caption"}
          </button>
        </div>

        <textarea
          rows={3}
          value={draftCaption}
          onChange={(e) => setDraftCaption(e.target.value)}
          placeholder="Your editable caption will appear here..."
          className="w-full rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <div className="flex items-center justify-between">
          <span className="text-xs text-indigo-400">{draftHashtags.join(" ")}</span>
          <button
            type="button"
            disabled={!draftCaption.trim() || createDraftMutation.isPending}
            onClick={() => createDraftMutation.mutate()}
            className="rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-4 py-1.5 text-xs font-medium text-white"
          >
            Save Editable Draft
          </button>
        </div>
      </div>

      {publishNotice && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-300">
          {publishNotice}
        </div>
      )}

      {/* Social Posts List with Inline Edit & Publish */}
      <div className="space-y-3">
        <h2 className="text-sm font-semibold">Social Posts</h2>
        {posts.length === 0 ? (
          <p className="text-xs text-slate-500">
            No social posts yet. Use Auto-Generate Caption above or send from Creative Studio.
          </p>
        ) : (
          posts.map((post) => (
            <div
              key={post.id}
              className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 space-y-2"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex items-center gap-2">
                  <span className="uppercase font-semibold text-indigo-400">{post.platform}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">{post.status}</span>
                </div>
                <div className="flex items-center gap-2">
                  {post.status === "draft" && editingPostId !== post.id && (
                    <button
                      type="button"
                      onClick={() => {
                        setEditingPostId(post.id);
                        setEditingCaption(post.caption);
                      }}
                      className="inline-flex items-center gap-1 rounded border border-slate-700 px-2.5 py-1 hover:bg-slate-800"
                    >
                      <Edit3 className="h-3 w-3" /> Edit
                    </button>
                  )}
                  {post.status === "draft" && (
                    <button
                      type="button"
                      onClick={() => publishMutation.mutate(post.id)}
                      disabled={publishMutation.isPending}
                      className="inline-flex items-center gap-1 rounded bg-indigo-600 hover:bg-indigo-500 px-3 py-1 font-medium text-white"
                    >
                      <Send className="h-3 w-3" /> Publish
                    </button>
                  )}
                </div>
              </div>

              {editingPostId === post.id ? (
                <div className="space-y-2">
                  <textarea
                    rows={3}
                    value={editingCaption}
                    onChange={(e) => setEditingCaption(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs"
                  />
                  <button
                    type="button"
                    onClick={() => updatePostMutation.mutate({ postId: post.id, caption: editingCaption })}
                    className="inline-flex items-center gap-1 rounded bg-emerald-600 px-3 py-1 text-xs text-white"
                  >
                    <Check className="h-3 w-3" /> Save Caption
                  </button>
                </div>
              ) : (
                <p className="text-xs text-slate-300 whitespace-pre-line">
                  {post.caption.replace(/[*`]/g, "").replace(/^#+\s*/gm, "")}
                </p>
              )}
            </div>
          ))
        )}
      </div>

      {/* Festival Calendar */}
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
    </div>
  );
}
