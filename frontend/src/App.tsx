import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "@/components/Layout";
import { api } from "@/lib/api";
import { AgentsPage } from "@/pages/AgentsPage";
import { AnalyticsPage } from "@/pages/AnalyticsPage";
import { AuthPage } from "@/pages/AuthPage";
import { CampaignsPage } from "@/pages/CampaignsPage";
import { CommandCenterPage } from "@/pages/CommandCenterPage";
import { CompetitorsPage } from "@/pages/CompetitorsPage";
import { CreativeStudioPage } from "@/pages/CreativeStudioPage";
import { ExperimentsPage } from "@/pages/ExperimentsPage";
import { IntegrationsPage } from "@/pages/IntegrationsPage";
import { IntelligencePage } from "@/pages/IntelligencePage";
import { MemoryPage } from "@/pages/MemoryPage";
import { OverviewPage } from "@/pages/OverviewPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { SandboxPage } from "@/pages/SandboxPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { SocialMediaPage } from "@/pages/SocialMediaPage";
import { StrategyPage } from "@/pages/StrategyPage";
import { useAppStore } from "@/stores/useAppStore";

export function App() {
  const { token, activeOrgId, activeBusinessId, setActiveOrgId } = useAppStore();

  const { data: me } = useQuery({
    queryKey: ["me", token],
    queryFn: api.me,
    enabled: Boolean(token),
  });

  const { data: businesses } = useQuery({
    queryKey: ["businesses", token],
    queryFn: api.listBusinesses,
    enabled: Boolean(token),
  });

  useEffect(() => {
    if (me && !activeOrgId && me.organizations.length > 0) {
      setActiveOrgId(me.organizations[0].id);
    }
  }, [me, activeOrgId, setActiveOrgId]);

  if (!token) {
    return <AuthPage />;
  }

  const currentBiz = businesses?.find((b) => b.id === activeBusinessId) || businesses?.[0];

  return (
    <BrowserRouter>
      <Layout emergencyStop={currentBiz?.emergency_stop}>
        <Routes>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/command-center" element={<CommandCenterPage />} />
          <Route path="/intelligence" element={<IntelligencePage />} />
          <Route path="/strategy" element={<StrategyPage />} />
          <Route path="/campaigns" element={<CampaignsPage />} />
          <Route path="/creative-studio" element={<CreativeStudioPage />} />
          <Route path="/social-media" element={<SocialMediaPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/experiments" element={<ExperimentsPage />} />
          <Route path="/sandbox" element={<SandboxPage />} />
          <Route path="/competitors" element={<CompetitorsPage />} />
          <Route path="/memory" element={<MemoryPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/integrations" element={<IntegrationsPage />} />
          <Route path="/agents" element={<AgentsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
export default App;
