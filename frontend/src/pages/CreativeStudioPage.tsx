import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Palette, Share2 } from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function CreativeStudioPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const [prompt, setPrompt] = useState("Create a Diwali greeting poster for my company");
  const [eventName, setEventName] = useState("Diwali");
  const [language, setLanguage] = useState("en");

  const { data: creatives = [] } = useQuery({
    queryKey: ["creatives", businessId],
    queryFn: () => api.listCreatives(businessId!),
    enabled: Boolean(businessId),
  });

  const genMutation = useMutation({
    mutationFn: () =>
      api.generateCreative(businessId!, {
        prompt,
        asset_type: "poster",
        event_name: eventName || undefined,
        language,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["creatives", businessId] });
    },
  });

  const draftMutation = useMutation({
    mutationFn: (payload: {
      creative_asset_id: string;
      platform: string;
      caption: string;
      hashtags: string[];
    }) => api.createSocialPost(businessId!, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["social-posts", businessId] });
    },
  });

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  function handleGenerate(e: FormEvent) {
    e.preventDefault();
    genMutation.mutate();
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Creative Studio</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Brand-aware AI poster & copy generator with multilingual support and platform-adapted variations.
        </p>
      </div>

      <form
        onSubmit={handleGenerate}
        className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-4 grid grid-cols-1 md:grid-cols-4 gap-3"
      >
        <input
          required
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Describe poster or ad creative..."
          className="md:col-span-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <input
          value={eventName}
          onChange={(e) => setEventName(e.target.value)}
          placeholder="Event (optional)"
          className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <div className="flex gap-2">
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent px-2.5 py-2 text-sm"
          >
            <option value="en" className="bg-slate-900">English</option>
            <option value="hi" className="bg-slate-900">Hindi</option>
            <option value="mr" className="bg-slate-900">Marathi</option>
          </select>
          <button
            type="submit"
            disabled={genMutation.isPending}
            className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 px-3 py-2 text-sm font-medium text-white"
          >
            <Palette className="h-4 w-4" />
            Generate
          </button>
        </div>
      </form>

      <div className="space-y-6">
        {creatives.map((asset) => (
          <div
            key={asset.id}
            className="rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/70 p-5 grid grid-cols-1 md:grid-cols-3 gap-6"
          >
            <div>
              {asset.svg_preview && (
                <div
                  className="rounded-lg overflow-hidden border border-slate-700 aspect-square"
                  dangerouslySetInnerHTML={{ __html: asset.svg_preview }}
                />
              )}
            </div>
            <div className="md:col-span-2 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <h2 className="font-semibold text-base">{asset.headline}</h2>
                {asset.is_simulated && (
                  <span className="text-[11px] px-2 py-0.5 rounded bg-amber-500/15 text-amber-400">
                    Simulated Poster
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-300">{asset.primary_text}</p>
              <div className="text-xs text-indigo-400">{asset.hashtags.join(" ")}</div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-2">
                {asset.variations.map((v) => (
                  <div
                    key={v.id}
                    className="rounded-lg border border-slate-200 dark:border-slate-800 p-2.5 text-xs space-y-1.5"
                  >
                    <div className="flex items-center justify-between font-semibold">
                      <span className="uppercase text-indigo-400">
                        {v.platform} ({v.aspect_ratio})
                      </span>
                      <button
                        type="button"
                        onClick={() =>
                          draftMutation.mutate({
                            creative_asset_id: asset.id,
                            platform: v.platform,
                            caption: v.adapted_caption,
                            hashtags: v.adapted_hashtags,
                          })
                        }
                        className="inline-flex items-center gap-1 text-[11px] text-emerald-400 hover:underline"
                      >
                        <Share2 className="h-3 w-3" /> Send to Drafts
                      </button>
                    </div>
                    <p className="text-slate-400 line-clamp-2">{v.adapted_caption}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
