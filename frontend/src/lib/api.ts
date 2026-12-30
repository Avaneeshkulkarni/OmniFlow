import { useAppStore } from "@/stores/useAppStore";
import type {
  AgentMemory,
  AgentRun,
  AgentStatus,
  AIConcept,
  AnalyticsBreakdown,
  ApprovalRequest,
  AudienceSegment,
  BrandAsset,
  BrandIdentity,
  BudgetConstraint,
  BusinessProfile,
  Campaign,
  CompetitorProfile,
  ConnectedAccount,
  CreativeAsset,
  CreativeDesign,
  DashboardSummary,
  DesignPage,
  DesignTemplate,
  Experiment,
  FestivalEvent,
  IntelligenceReport,
  MarketingReport,
  MarketingStrategy,
  MeResponse,
  MetaOAuthStatus,
  OptimizationRecommendation,
  SandboxSimulation,
  SocialPost,
  SocialVariant,
} from "@/types/domain";

const API_BASE = "/api/v1";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const { token, activeOrgId } = useAppStore.getState();
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (activeOrgId) headers.set("X-Organization-Id", activeOrgId);

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    const err = await response.json().catch(() => ({ detail: response.statusText }));
    throw new Error(err.detail || "API request failed");
  }
  return response.json() as Promise<T>;
}

export const api = {
  register: (body: {
    email: string;
    full_name: string;
    password: string;
    organization_name: string;
    is_agency: boolean;
  }) => request<{ access_token: string }>("/auth/register", { method: "POST", body: JSON.stringify(body) }),

  login: (body: { email: string; password: string }) =>
    request<{ access_token: string }>("/auth/login", { method: "POST", body: JSON.stringify(body) }),

  me: () => request<MeResponse>("/auth/me"),

  listBusinesses: () => request<BusinessProfile[]>("/businesses"),

  createBusiness: (body: {
    name: string;
    industry: string;
    business_type: string;
    website_url?: string;
    currency: string;
    autonomy_mode: string;
  }) => request<BusinessProfile>("/businesses", { method: "POST", body: JSON.stringify(body) }),

  getDashboard: (businessId: string) =>
    request<DashboardSummary>(`/businesses/${businessId}/dashboard`),

  getBrandIdentity: (businessId: string) =>
    request<BrandIdentity>(`/businesses/${businessId}/brand-identity`),

  upsertBrandIdentity: (businessId: string, body: BrandIdentity) =>
    request<BrandIdentity>(`/businesses/${businessId}/brand-identity`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),

  getBudgetConstraints: (businessId: string) =>
    request<BudgetConstraint>(`/businesses/${businessId}/budget-constraints`),

  updateBudgetConstraints: (businessId: string, body: BudgetConstraint) =>
    request<BudgetConstraint>(`/businesses/${businessId}/budget-constraints`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),

  toggleEmergencyStop: (businessId: string, active: boolean) =>
    request<BusinessProfile>(`/businesses/${businessId}/emergency-stop?active=${active}`, {
      method: "POST",
    }),

  executeCommand: (
    businessId: string,
    body: { objective: string; proposed_daily_budget: number; campaign_objective: string }
  ) =>
    request<AgentRun>(`/businesses/${businessId}/command`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listAgentRuns: (businessId: string) =>
    request<AgentRun[]>(`/businesses/${businessId}/agent-runs`),

  listAgents: (businessId: string) =>
    request<AgentStatus[]>(`/businesses/${businessId}/agents`),

  updateAgentConfig: (businessId: string, agentName: string, is_enabled: boolean) =>
    request<AgentStatus>(`/businesses/${businessId}/agents/${agentName}`, {
      method: "PATCH",
      body: JSON.stringify({ is_enabled, settings_json: {} }),
    }),

  listApprovals: (businessId: string) =>
    request<ApprovalRequest[]>(`/businesses/${businessId}/approvals`),

  decideApproval: (businessId: string, approvalId: string, decision: "approved" | "rejected") =>
    request<ApprovalRequest>(`/businesses/${businessId}/approvals/${approvalId}/decide`, {
      method: "POST",
      body: JSON.stringify({ decision }),
    }),

  listMemories: (businessId: string, q?: string) =>
    request<AgentMemory[]>(
      `/businesses/${businessId}/memory${q ? `?q=${encodeURIComponent(q)}` : ""}`
    ),

  createMemory: (
    businessId: string,
    body: {
      memory_type: string;
      title: string;
      content: string;
      tags: string[];
      outcome_status: string;
    }
  ) =>
    request<AgentMemory>(`/businesses/${businessId}/memory`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listIntelligence: (businessId: string) =>
    request<IntelligenceReport[]>(`/businesses/${businessId}/intelligence`),

  generateIntelligence: (businessId: string, focus_area: string) =>
    request<IntelligenceReport>(`/businesses/${businessId}/intelligence/generate`, {
      method: "POST",
      body: JSON.stringify({ focus_area }),
    }),

  listAudiences: (businessId: string) =>
    request<AudienceSegment[]>(`/businesses/${businessId}/audiences`),

  listCompetitors: (businessId: string) =>
    request<CompetitorProfile[]>(`/businesses/${businessId}/competitors`),

  createCompetitor: (
    businessId: string,
    body: { name: string; website_url?: string; positioning: string; source_url?: string }
  ) =>
    request<CompetitorProfile>(`/businesses/${businessId}/competitors`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  compareCompetitors: (businessId: string) =>
    request<{
      business_name: string;
      summary: string;
      is_simulated: boolean;
      comparisons: Array<{
        competitor: string;
        positioning_gap: string;
        their_strength: string;
        their_weakness: string;
        winning_angle: string;
      }>;
    }>(`/businesses/${businessId}/competitors/compare`, { method: "POST" }),

  listStrategies: (businessId: string) =>
    request<MarketingStrategy[]>(`/businesses/${businessId}/strategies`),

  generateStrategy: (
    businessId: string,
    body: { objective: string; monthly_budget: number; target_audience_summary: string }
  ) =>
    request<MarketingStrategy>(`/businesses/${businessId}/strategies/generate`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listReports: (businessId: string) =>
    request<MarketingReport[]>(`/businesses/${businessId}/reports`),

  generateReport: (businessId: string, report_type: "daily" | "weekly" | "monthly") =>
    request<MarketingReport>(`/businesses/${businessId}/reports/generate`, {
      method: "POST",
      body: JSON.stringify({ report_type }),
    }),

  listCreatives: (businessId: string) =>
    request<CreativeAsset[]>(`/businesses/${businessId}/creatives`),

  generateCreative: (
    businessId: string,
    body: {
      prompt: string;
      asset_type: string;
      template?: string;
      include_company_info?: boolean;
      event_name?: string;
      language: string;
    }
  ) =>
    request<CreativeAsset>(`/businesses/${businessId}/creatives/generate`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listSocialPosts: (businessId: string) =>
    request<SocialPost[]>(`/businesses/${businessId}/social-posts`),

  createSocialPost: (
    businessId: string,
    body: { creative_asset_id?: string; platform: string; caption: string; hashtags: string[] }
  ) =>
    request<SocialPost>(`/businesses/${businessId}/social-posts`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  publishSocialPost: (businessId: string, postId: string) =>
    request<SocialPost>(`/businesses/${businessId}/social-posts/${postId}/publish`, {
      method: "POST",
    }),

  generateSocialCaption: (
    businessId: string,
    body: { platform: string; topic: string; tone?: string }
  ) =>
    request<{ platform: string; caption: string; hashtags: string[] }>(
      `/businesses/${businessId}/social-posts/generate-caption`,
      { method: "POST", body: JSON.stringify(body) }
    ),

  updateSocialPost: (
    businessId: string,
    postId: string,
    body: { caption: string; hashtags?: string[] }
  ) =>
    request<SocialPost>(`/businesses/${businessId}/social-posts/${postId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),

  getCalendar: (businessId: string) =>
    request<FestivalEvent[]>(`/businesses/${businessId}/calendar`),

  listIntegrations: (businessId: string) =>
    request<ConnectedAccount[]>(`/businesses/${businessId}/integrations`),

  getMetaOAuthStatus: (businessId: string) =>
    request<MetaOAuthStatus>(`/businesses/${businessId}/integrations/meta/oauth-url`),

  connectDemoMeta: (businessId: string) =>
    request<ConnectedAccount>(`/businesses/${businessId}/integrations/connect-demo`, {
      method: "POST",
    }),

  listCampaigns: (businessId: string) =>
    request<Campaign[]>(`/businesses/${businessId}/campaigns`),

  createCampaign: (
    businessId: string,
    body: { name: string; objective: string; daily_budget: number; provider: string }
  ) =>
    request<Campaign>(`/businesses/${businessId}/campaigns`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  pauseCampaign: (businessId: string, campaignId: string) =>
    request<Campaign>(`/businesses/${businessId}/campaigns/${campaignId}/pause`, { method: "POST" }),

  resumeCampaign: (businessId: string, campaignId: string) =>
    request<Campaign>(`/businesses/${businessId}/campaigns/${campaignId}/resume`, {
      method: "POST",
    }),

  syncCampaignInsights: (businessId: string, campaignId: string) =>
    request<{ synced: boolean; is_simulated: boolean }>(
      `/businesses/${businessId}/campaigns/${campaignId}/sync-insights`,
      { method: "POST" }
    ),

  getAnalytics: (businessId: string, startDate?: string, endDate?: string) => {
    const params = new URLSearchParams();
    if (startDate) params.set("start_date", startDate);
    if (endDate) params.set("end_date", endDate);
    const qs = params.toString();
    return request<AnalyticsBreakdown>(`/businesses/${businessId}/analytics${qs ? `?${qs}` : ""}`);
  },

  listOptimizations: (businessId: string) =>
    request<OptimizationRecommendation[]>(`/businesses/${businessId}/optimizations`),

  analyzeOptimizations: (businessId: string) =>
    request<OptimizationRecommendation[]>(`/businesses/${businessId}/optimizations/analyze`, {
      method: "POST",
    }),

  applyOptimization: (businessId: string, recId: string) =>
    request<OptimizationRecommendation>(`/businesses/${businessId}/optimizations/${recId}/apply`, {
      method: "POST",
    }),

  listExperiments: (businessId: string) =>
    request<Experiment[]>(`/businesses/${businessId}/experiments`),

  createExperiment: (
    businessId: string,
    body: {
      name: string;
      hypothesis: string;
      experiment_type: string;
      min_sample_size: number;
      variants: Array<{ name: string; impressions: number; clicks: number; conversions: number; spend: number }>;
    }
  ) =>
    request<Experiment>(`/businesses/${businessId}/experiments`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  evaluateExperiment: (businessId: string, experimentId: string) =>
    request<Experiment>(`/businesses/${businessId}/experiments/${experimentId}/evaluate`, {
      method: "POST",
    }),

  simulateSandbox: (
    businessId: string,
    scenarios: Array<{ name: string; daily_budget: number; campaigns_count: number; days: number }>
  ) =>
    request<SandboxSimulation>(`/businesses/${businessId}/sandbox/simulate`, {
      method: "POST",
      body: JSON.stringify({ scenarios }),
    }),

  // Creative Studio v2 (Canva-like Editor)
  getBrandKit: (businessId: string) =>
    request<BrandIdentity>(`/creative/brand?business_id=${businessId}`),

  listBrandAssets: (businessId: string) =>
    request<BrandAsset[]>(`/creative/brand/assets?business_id=${businessId}`),

  uploadBrandAsset: (
    businessId: string,
    body: { asset_type: string; name: string; data_url: string; mime_type: string }
  ) =>
    request<BrandAsset>(`/creative/brand/assets?business_id=${businessId}`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  listTemplates: (category?: string, q?: string) => {
    const params = new URLSearchParams();
    if (category) params.set("category", category);
    if (q) params.set("q", q);
    const qs = params.toString();
    return request<DesignTemplate[]>(`/creative/templates${qs ? `?${qs}` : ""}`);
  },

  toggleFavoriteTemplate: (templateId: string) =>
    request<{ is_favorite: boolean }>(`/creative/templates/${templateId}/favorite`, {
      method: "POST",
    }),

  listDesigns: (businessId: string) =>
    request<CreativeDesign[]>(`/creative/designs?business_id=${businessId}`),

  createDesign: (
    businessId: string,
    body: { title: string; template_id?: string; pages: DesignPage[] }
  ) =>
    request<CreativeDesign>(`/creative/designs?business_id=${businessId}`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  updateDesign: (
    businessId: string,
    designId: string,
    body: { title?: string; version_note?: string; pages?: DesignPage[] }
  ) =>
    request<CreativeDesign>(`/creative/designs/${designId}?business_id=${businessId}`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),

  generateAIConcepts: (
    businessId: string,
    body: {
      prompt: string;
      occasion?: string;
      offer?: string;
      language: string;
      design_style: string;
      width: number;
      height: number;
    }
  ) =>
    request<{ job_id: string; provider: string; is_simulated: boolean; concepts: AIConcept[] }>(
      `/creative/generate?business_id=${businessId}`,
      { method: "POST", body: JSON.stringify(body) }
    ),

  adaptDesignPlatforms: (businessId: string, designId: string, platforms: string[]) =>
    request<SocialVariant[]>(`/creative/designs/${designId}/adapt?business_id=${businessId}`, {
      method: "POST",
      body: JSON.stringify({ platforms }),
    }),
};
