export type AutonomyMode = "advisory" | "approval" | "autonomous";

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  plan_tier: string;
  is_agency: boolean;
  role: string;
}

export interface MeResponse {
  user: User;
  organizations: Organization[];
}

export interface BusinessProfile {
  id: string;
  organization_id: string;
  name: string;
  industry: string;
  business_type: string;
  website_url: string | null;
  description: string | null;
  currency: string;
  timezone: string;
  autonomy_mode: AutonomyMode;
  emergency_stop: boolean;
  created_at: string;
}

export interface BrandIdentity {
  id?: string;
  business_id?: string;
  company_name: string;
  logo_url?: string | null;
  brand_colors: string[];
  fonts: string[];
  brand_guidelines?: string | null;
  website?: string | null;
  contact_info?: Record<string, string>;
  products: string[];
  services: string[];
  brand_tone: string;
  target_customers?: string | null;
  preferred_creative_styles: string[];
}

export interface BudgetConstraint {
  max_daily_budget: number;
  max_monthly_budget: number;
  max_campaign_spend: number;
  max_budget_increase_pct: number;
  require_approval_above: number;
  allowed_objectives: string[];
}

export interface DashboardSummary {
  business_id: string;
  is_data_simulated: boolean;
  data_notice: string;
  total_spend: number;
  impressions: number;
  clicks: number;
  conversions: number;
  ctr: number;
  cpc: number;
  cpa: number;
  roas: number;
  active_campaigns: number;
  pending_approvals: number;
  emergency_stop: boolean;
  autonomy_mode: AutonomyMode;
  recent_audit_actions: Array<{
    id: string;
    action: string;
    actor_type: string;
    created_at: string;
    details: Record<string, unknown>;
  }>;
}

export interface AgentTask {
  id: string;
  agent_name: string;
  step_order: number;
  description: string;
  status: string;
  output_data: Record<string, unknown> | null;
}

export interface AgentRun {
  id: string;
  agent_name: string;
  objective: string;
  status: string;
  input_payload: Record<string, unknown>;
  output_payload: Record<string, unknown> | null;
  created_at: string;
  tasks: AgentTask[];
}

export interface AgentStatus {
  name: string;
  display_name: string;
  description: string;
  tools: string[];
  permissions: string[];
  is_enabled: boolean;
  successful_runs: number;
  failed_runs: number;
  last_execution: string | null;
}

export interface ApprovalRequest {
  id: string;
  agent_run_id: string | null;
  action_type: string;
  summary: string;
  proposed_payload: Record<string, unknown>;
  estimated_spend: number;
  status: "pending" | "approved" | "rejected";
  created_at: string;
  decided_at: string | null;
}

export interface AgentMemory {
  id: string;
  business_id: string;
  memory_type: "campaign_outcome" | "experiment" | "insight" | "preference";
  title: string;
  content: string;
  tags: string[];
  outcome_status: "positive" | "negative" | "neutral";
  created_at: string;
}

export interface IntelligenceReport {
  id: string;
  title: string;
  market_summary: string;
  opportunity_score: number;
  swot_analysis: Record<string, string[]>;
  trends: string[];
  sources: Array<{ label: string; url: string; retrieved_at: string; is_simulated?: boolean }>;
  is_simulated: boolean;
  created_at: string;
}

export interface BrandAsset {
  id: string;
  business_id: string;
  asset_type: string;
  name: string;
  data_url: string;
  mime_type: string;
  created_at: string;
}

export interface DesignTemplate {
  id: string;
  name: string;
  category: string;
  subcategory: string;
  design_style: string;
  width: number;
  height: number;
  supported_platforms: string[];
  thumbnail_svg: string;
  document_json: Record<string, unknown>;
  is_system: boolean;
  is_favorite: boolean;
}

export interface DesignPage {
  id?: string;
  page_order: number;
  name: string;
  width: number;
  height: number;
  background: string;
  document_json: Record<string, unknown>;
}

export interface CreativeDesign {
  id: string;
  business_id: string;
  template_id: string | null;
  title: string;
  schema_version: string;
  status: string;
  created_at: string;
  updated_at: string;
  pages: DesignPage[];
}

export interface AIConcept {
  concept_name: string;
  layout_type: string;
  rationale: string;
  document_json: Record<string, unknown>;
}

export interface SocialVariant {
  id: string;
  platform: string;
  width: number;
  height: number;
  has_overflow_warning: boolean;
  document_json: Record<string, unknown>;
  caption: string;
  hashtags: string[];
  cta: string;
}

export interface AnalyticsBreakdown {
  business_id: string;
  attribution_note: string;
  channels: Array<{
    channel: string;
    spend: number;
    impressions: number;
    clicks: number;
    conversions: number;
    platform_reported_revenue: number;
    verified_business_revenue: number;
    roas_platform: number;
    roas_verified: number;
    ctr: number;
    cpc: number;
    cpa: number;
  }>;
}

export interface OptimizationRecommendation {
  id: string;
  title: string;
  what_happened: string;
  why_it_happened: string;
  evidence: Record<string, unknown>;
  proposed_action: string;
  expected_outcome: string;
  risks: string;
  confidence_score: number;
  status: string;
}

export interface Experiment {
  id: string;
  name: string;
  hypothesis: string;
  experiment_type: string;
  min_sample_size: number;
  status: string;
  winner_variant_id: string | null;
  p_value: number | null;
  conclusion_note: string | null;
  variants: Array<{
    id: string;
    name: string;
    impressions: number;
    clicks: number;
    conversions: number;
    spend: number;
  }>;
}

export interface SandboxSimulation {
  is_assumption_based: boolean;
  basis_note: string;
  scenarios: Array<{
    name: string;
    total_budget: number;
    projected_conversions_low: number;
    projected_conversions_mid: number;
    projected_conversions_high: number;
    projected_roas_mid: number;
    projected_cac_mid: number;
  }>;
}

export interface CreativeVariation {
  id: string;
  platform: string;
  aspect_ratio: string;
  adapted_caption: string;
  adapted_hashtags: string[];
  tone: string;
}

export interface CreativeAsset {
  id: string;
  title: string;
  asset_type: string;
  event_name: string | null;
  language: string;
  headline: string;
  primary_text: string;
  cta: string;
  hashtags: string[];
  svg_preview: string | null;
  is_simulated: boolean;
  created_at: string;
  variations: CreativeVariation[];
}

export interface SocialPost {
  id: string;
  creative_asset_id: string | null;
  platform: string;
  caption: string;
  hashtags: string[];
  status: string;
  scheduled_for: string | null;
  external_post_id: string | null;
  is_simulated: boolean;
  created_at: string;
}

export interface BrandAsset {
  id: string;
  business_id: string;
  asset_type: string;
  name: string;
  data_url: string;
  mime_type: string;
  created_at: string;
}

export interface DesignTemplate {
  id: string;
  name: string;
  category: string;
  subcategory: string;
  design_style: string;
  width: number;
  height: number;
  supported_platforms: string[];
  thumbnail_svg: string;
  document_json: Record<string, unknown>;
  is_system: boolean;
  is_favorite: boolean;
}

export interface DesignPage {
  id?: string;
  page_order: number;
  name: string;
  width: number;
  height: number;
  background: string;
  document_json: Record<string, unknown>;
}

export interface CreativeDesign {
  id: string;
  business_id: string;
  template_id: string | null;
  title: string;
  schema_version: string;
  status: string;
  created_at: string;
  updated_at: string;
  pages: DesignPage[];
}

export interface AIConcept {
  concept_name: string;
  layout_type: string;
  rationale: string;
  document_json: Record<string, unknown>;
}

export interface SocialVariant {
  id: string;
  platform: string;
  width: number;
  height: number;
  has_overflow_warning: boolean;
  document_json: Record<string, unknown>;
  caption: string;
  hashtags: string[];
  cta: string;
}

export interface AnalyticsBreakdown {
  business_id: string;
  attribution_note: string;
  channels: Array<{
    channel: string;
    spend: number;
    impressions: number;
    clicks: number;
    conversions: number;
    platform_reported_revenue: number;
    verified_business_revenue: number;
    roas_platform: number;
    roas_verified: number;
    ctr: number;
    cpc: number;
    cpa: number;
  }>;
}

export interface OptimizationRecommendation {
  id: string;
  title: string;
  what_happened: string;
  why_it_happened: string;
  evidence: Record<string, unknown>;
  proposed_action: string;
  expected_outcome: string;
  risks: string;
  confidence_score: number;
  status: string;
}

export interface Experiment {
  id: string;
  name: string;
  hypothesis: string;
  experiment_type: string;
  min_sample_size: number;
  status: string;
  winner_variant_id: string | null;
  p_value: number | null;
  conclusion_note: string | null;
  variants: Array<{
    id: string;
    name: string;
    impressions: number;
    clicks: number;
    conversions: number;
    spend: number;
  }>;
}

export interface SandboxSimulation {
  is_assumption_based: boolean;
  basis_note: string;
  scenarios: Array<{
    name: string;
    total_budget: number;
    projected_conversions_low: number;
    projected_conversions_mid: number;
    projected_conversions_high: number;
    projected_roas_mid: number;
    projected_cac_mid: number;
  }>;
}

export interface FestivalEvent {
  id: string;
  name: string;
  event_date: string;
  category: string;
  region: string;
  relevance_note: string;
}

export interface ConnectedAccount {
  id: string;
  provider: string;
  account_type: string;
  external_account_id: string;
  account_name: string;
  is_demo: boolean;
  status: string;
  created_at: string;
}

export interface MetaOAuthStatus {
  configured: boolean;
  oauth_url: string | null;
  required_env_vars: string[];
}

export interface Campaign {
  id: string;
  provider: string;
  external_campaign_id: string | null;
  name: string;
  objective: string;
  daily_budget: number;
  status: string;
  is_simulated: boolean;
  created_at: string;
}

export interface BrandAsset {
  id: string;
  business_id: string;
  asset_type: string;
  name: string;
  data_url: string;
  mime_type: string;
  created_at: string;
}

export interface DesignTemplate {
  id: string;
  name: string;
  category: string;
  subcategory: string;
  design_style: string;
  width: number;
  height: number;
  supported_platforms: string[];
  thumbnail_svg: string;
  document_json: Record<string, unknown>;
  is_system: boolean;
  is_favorite: boolean;
}

export interface DesignPage {
  id?: string;
  page_order: number;
  name: string;
  width: number;
  height: number;
  background: string;
  document_json: Record<string, unknown>;
}

export interface CreativeDesign {
  id: string;
  business_id: string;
  template_id: string | null;
  title: string;
  schema_version: string;
  status: string;
  created_at: string;
  updated_at: string;
  pages: DesignPage[];
}

export interface AIConcept {
  concept_name: string;
  layout_type: string;
  rationale: string;
  document_json: Record<string, unknown>;
}

export interface SocialVariant {
  id: string;
  platform: string;
  width: number;
  height: number;
  has_overflow_warning: boolean;
  document_json: Record<string, unknown>;
  caption: string;
  hashtags: string[];
  cta: string;
}

export interface AnalyticsBreakdown {
  business_id: string;
  attribution_note: string;
  channels: Array<{
    channel: string;
    spend: number;
    impressions: number;
    clicks: number;
    conversions: number;
    platform_reported_revenue: number;
    verified_business_revenue: number;
    roas_platform: number;
    roas_verified: number;
    ctr: number;
    cpc: number;
    cpa: number;
  }>;
}

export interface OptimizationRecommendation {
  id: string;
  title: string;
  what_happened: string;
  why_it_happened: string;
  evidence: Record<string, unknown>;
  proposed_action: string;
  expected_outcome: string;
  risks: string;
  confidence_score: number;
  status: string;
}

export interface Experiment {
  id: string;
  name: string;
  hypothesis: string;
  experiment_type: string;
  min_sample_size: number;
  status: string;
  winner_variant_id: string | null;
  p_value: number | null;
  conclusion_note: string | null;
  variants: Array<{
    id: string;
    name: string;
    impressions: number;
    clicks: number;
    conversions: number;
    spend: number;
  }>;
}

export interface SandboxSimulation {
  is_assumption_based: boolean;
  basis_note: string;
  scenarios: Array<{
    name: string;
    total_budget: number;
    projected_conversions_low: number;
    projected_conversions_mid: number;
    projected_conversions_high: number;
    projected_roas_mid: number;
    projected_cac_mid: number;
  }>;
}

export interface AudienceSegment {
  id: string;
  name: string;
  demographics: string;
  pain_points: string[];
  interests: string[];
  recommended_channels: string[];
}

export interface CompetitorProfile {
  id: string;
  name: string;
  website_url: string | null;
  positioning: string;
  messaging_notes: string | null;
  strengths: string[];
  weaknesses: string[];
  source_url: string | null;
  researched_at: string;
}

export interface MarketingStrategy {
  id: string;
  title: string;
  objective: string;
  monthly_budget: number;
  channel_allocation: Array<{ channel: string; share_pct: number; budget: number }>;
  funnel_design: Record<string, string>;
  campaign_calendar: Array<{ week: number; focus: string }>;
  assumptions: string[];
  status: string;
  created_at: string;
}

export interface MarketingReport {
  id: string;
  report_type: string;
  title: string;
  summary: string;
  metrics_snapshot: Record<string, number>;
  recommendations: string[];
  is_simulated: boolean;
  created_at: string;
}

export interface BrandAsset {
  id: string;
  business_id: string;
  asset_type: string;
  name: string;
  data_url: string;
  mime_type: string;
  created_at: string;
}

export interface DesignTemplate {
  id: string;
  name: string;
  category: string;
  subcategory: string;
  design_style: string;
  width: number;
  height: number;
  supported_platforms: string[];
  thumbnail_svg: string;
  document_json: Record<string, unknown>;
  is_system: boolean;
  is_favorite: boolean;
}

export interface DesignPage {
  id?: string;
  page_order: number;
  name: string;
  width: number;
  height: number;
  background: string;
  document_json: Record<string, unknown>;
}

export interface CreativeDesign {
  id: string;
  business_id: string;
  template_id: string | null;
  title: string;
  schema_version: string;
  status: string;
  created_at: string;
  updated_at: string;
  pages: DesignPage[];
}

export interface AIConcept {
  concept_name: string;
  layout_type: string;
  rationale: string;
  document_json: Record<string, unknown>;
}

export interface SocialVariant {
  id: string;
  platform: string;
  width: number;
  height: number;
  has_overflow_warning: boolean;
  document_json: Record<string, unknown>;
  caption: string;
  hashtags: string[];
  cta: string;
}

export interface AnalyticsBreakdown {
  business_id: string;
  attribution_note: string;
  channels: Array<{
    channel: string;
    spend: number;
    impressions: number;
    clicks: number;
    conversions: number;
    platform_reported_revenue: number;
    verified_business_revenue: number;
    roas_platform: number;
    roas_verified: number;
    ctr: number;
    cpc: number;
    cpa: number;
  }>;
}

export interface OptimizationRecommendation {
  id: string;
  title: string;
  what_happened: string;
  why_it_happened: string;
  evidence: Record<string, unknown>;
  proposed_action: string;
  expected_outcome: string;
  risks: string;
  confidence_score: number;
  status: string;
}

export interface Experiment {
  id: string;
  name: string;
  hypothesis: string;
  experiment_type: string;
  min_sample_size: number;
  status: string;
  winner_variant_id: string | null;
  p_value: number | null;
  conclusion_note: string | null;
  variants: Array<{
    id: string;
    name: string;
    impressions: number;
    clicks: number;
    conversions: number;
    spend: number;
  }>;
}

export interface SandboxSimulation {
  is_assumption_based: boolean;
  basis_note: string;
  scenarios: Array<{
    name: string;
    total_budget: number;
    projected_conversions_low: number;
    projected_conversions_mid: number;
    projected_conversions_high: number;
    projected_roas_mid: number;
    projected_cac_mid: number;
  }>;
}

export interface CreativeVariation {
  id: string;
  platform: string;
  aspect_ratio: string;
  adapted_caption: string;
  adapted_hashtags: string[];
  tone: string;
}

export interface CreativeAsset {
  id: string;
  title: string;
  asset_type: string;
  event_name: string | null;
  language: string;
  headline: string;
  primary_text: string;
  cta: string;
  hashtags: string[];
  svg_preview: string | null;
  is_simulated: boolean;
  created_at: string;
  variations: CreativeVariation[];
}

export interface SocialPost {
  id: string;
  creative_asset_id: string | null;
  platform: string;
  caption: string;
  hashtags: string[];
  status: string;
  scheduled_for: string | null;
  external_post_id: string | null;
  is_simulated: boolean;
  created_at: string;
}

export interface BrandAsset {
  id: string;
  business_id: string;
  asset_type: string;
  name: string;
  data_url: string;
  mime_type: string;
  created_at: string;
}

export interface DesignTemplate {
  id: string;
  name: string;
  category: string;
  subcategory: string;
  design_style: string;
  width: number;
  height: number;
  supported_platforms: string[];
  thumbnail_svg: string;
  document_json: Record<string, unknown>;
  is_system: boolean;
  is_favorite: boolean;
}

export interface DesignPage {
  id?: string;
  page_order: number;
  name: string;
  width: number;
  height: number;
  background: string;
  document_json: Record<string, unknown>;
}

export interface CreativeDesign {
  id: string;
  business_id: string;
  template_id: string | null;
  title: string;
  schema_version: string;
  status: string;
  created_at: string;
  updated_at: string;
  pages: DesignPage[];
}

export interface AIConcept {
  concept_name: string;
  layout_type: string;
  rationale: string;
  document_json: Record<string, unknown>;
}

export interface SocialVariant {
  id: string;
  platform: string;
  width: number;
  height: number;
  has_overflow_warning: boolean;
  document_json: Record<string, unknown>;
  caption: string;
  hashtags: string[];
  cta: string;
}

export interface AnalyticsBreakdown {
  business_id: string;
  attribution_note: string;
  channels: Array<{
    channel: string;
    spend: number;
    impressions: number;
    clicks: number;
    conversions: number;
    platform_reported_revenue: number;
    verified_business_revenue: number;
    roas_platform: number;
    roas_verified: number;
    ctr: number;
    cpc: number;
    cpa: number;
  }>;
}

export interface OptimizationRecommendation {
  id: string;
  title: string;
  what_happened: string;
  why_it_happened: string;
  evidence: Record<string, unknown>;
  proposed_action: string;
  expected_outcome: string;
  risks: string;
  confidence_score: number;
  status: string;
}

export interface Experiment {
  id: string;
  name: string;
  hypothesis: string;
  experiment_type: string;
  min_sample_size: number;
  status: string;
  winner_variant_id: string | null;
  p_value: number | null;
  conclusion_note: string | null;
  variants: Array<{
    id: string;
    name: string;
    impressions: number;
    clicks: number;
    conversions: number;
    spend: number;
  }>;
}

export interface SandboxSimulation {
  is_assumption_based: boolean;
  basis_note: string;
  scenarios: Array<{
    name: string;
    total_budget: number;
    projected_conversions_low: number;
    projected_conversions_mid: number;
    projected_conversions_high: number;
    projected_roas_mid: number;
    projected_cac_mid: number;
  }>;
}

export interface FestivalEvent {
  id: string;
  name: string;
  event_date: string;
  category: string;
  region: string;
  relevance_note: string;
}

export interface ConnectedAccount {
  id: string;
  provider: string;
  account_type: string;
  external_account_id: string;
  account_name: string;
  is_demo: boolean;
  status: string;
  created_at: string;
}

export interface MetaOAuthStatus {
  configured: boolean;
  oauth_url: string | null;
  required_env_vars: string[];
}

export interface Campaign {
  id: string;
  provider: string;
  external_campaign_id: string | null;
  name: string;
  objective: string;
  daily_budget: number;
  status: string;
  is_simulated: boolean;
  created_at: string;
}

export interface BrandAsset {
  id: string;
  business_id: string;
  asset_type: string;
  name: string;
  data_url: string;
  mime_type: string;
  created_at: string;
}

export interface DesignTemplate {
  id: string;
  name: string;
  category: string;
  subcategory: string;
  design_style: string;
  width: number;
  height: number;
  supported_platforms: string[];
  thumbnail_svg: string;
  document_json: Record<string, unknown>;
  is_system: boolean;
  is_favorite: boolean;
}

export interface DesignPage {
  id?: string;
  page_order: number;
  name: string;
  width: number;
  height: number;
  background: string;
  document_json: Record<string, unknown>;
}

export interface CreativeDesign {
  id: string;
  business_id: string;
  template_id: string | null;
  title: string;
  schema_version: string;
  status: string;
  created_at: string;
  updated_at: string;
  pages: DesignPage[];
}

export interface AIConcept {
  concept_name: string;
  layout_type: string;
  rationale: string;
  document_json: Record<string, unknown>;
}

export interface SocialVariant {
  id: string;
  platform: string;
  width: number;
  height: number;
  has_overflow_warning: boolean;
  document_json: Record<string, unknown>;
  caption: string;
  hashtags: string[];
  cta: string;
}

export interface AnalyticsBreakdown {
  business_id: string;
  attribution_note: string;
  channels: Array<{
    channel: string;
    spend: number;
    impressions: number;
    clicks: number;
    conversions: number;
    platform_reported_revenue: number;
    verified_business_revenue: number;
    roas_platform: number;
    roas_verified: number;
    ctr: number;
    cpc: number;
    cpa: number;
  }>;
}

export interface OptimizationRecommendation {
  id: string;
  title: string;
  what_happened: string;
  why_it_happened: string;
  evidence: Record<string, unknown>;
  proposed_action: string;
  expected_outcome: string;
  risks: string;
  confidence_score: number;
  status: string;
}

export interface Experiment {
  id: string;
  name: string;
  hypothesis: string;
  experiment_type: string;
  min_sample_size: number;
  status: string;
  winner_variant_id: string | null;
  p_value: number | null;
  conclusion_note: string | null;
  variants: Array<{
    id: string;
    name: string;
    impressions: number;
    clicks: number;
    conversions: number;
    spend: number;
  }>;
}

export interface SandboxSimulation {
  is_assumption_based: boolean;
  basis_note: string;
  scenarios: Array<{
    name: string;
    total_budget: number;
    projected_conversions_low: number;
    projected_conversions_mid: number;
    projected_conversions_high: number;
    projected_roas_mid: number;
    projected_cac_mid: number;
  }>;
}
