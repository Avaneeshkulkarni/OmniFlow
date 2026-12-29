import { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bot,
  Brain,
  Calendar,
  Compass,
  FileText,
  FlaskConical,
  LayoutDashboard,
  LogOut,
  Megaphone,
  Moon,
  Palette,
  Plug,
  Radar,
  Settings,
  Share2,
  ShieldAlert,
  Sparkles,
  Sun,
  Terminal,
} from "lucide-react";
import { useAppStore } from "@/stores/useAppStore";

export const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/command-center", label: "AI Command Center", icon: Terminal },
  { to: "/intelligence", label: "Marketing Intelligence", icon: Radar },
  { to: "/strategy", label: "Strategy Planner", icon: Compass },
  { to: "/campaigns", label: "Campaign Manager", icon: Megaphone },
  { to: "/creative-studio", label: "Creative Studio", icon: Palette },
  { to: "/social-media", label: "Social Media", icon: Share2 },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/experiments", label: "Experiments", icon: FlaskConical },
  { to: "/sandbox", label: "Marketing Sandbox", icon: Activity },
  { to: "/competitors", label: "Competitor Intelligence", icon: Sparkles },
  { to: "/memory", label: "Marketing Memory", icon: Brain },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/integrations", label: "Integrations", icon: Plug },
  { to: "/agents", label: "Agent Management", icon: Bot },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Layout({
  children,
  emergencyStop,
}: {
  children: ReactNode;
  emergencyStop?: boolean;
}) {
  const { theme, toggleTheme, logout } = useAppStore();

  return (
    <div className="min-h-screen flex bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <aside className="w-64 shrink-0 border-r border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/60 flex flex-col">
        <div className="h-14 px-4 flex items-center justify-between border-b border-slate-200 dark:border-slate-800">
          <div className="flex items-center gap-2 font-semibold tracking-tight">
            <span className="h-7 w-7 rounded-lg bg-indigo-600 text-white grid place-items-center text-xs font-bold">
              OF
            </span>
            <span>OmniFlow</span>
            <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-indigo-500/15 text-indigo-500 font-medium">
              MetaOS
            </span>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto p-2 space-y-0.5">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-colors ${
                    isActive
                      ? "bg-indigo-600 text-white font-medium"
                      : "text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <button
            type="button"
            onClick={toggleTheme}
            className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-md border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            {theme === "dark" ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            {theme === "dark" ? "Light" : "Dark"}
          </button>
          <button
            type="button"
            onClick={logout}
            className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-md text-rose-500 hover:bg-rose-500/10"
          >
            <LogOut className="h-3.5 w-3.5" />
            Sign out
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        {emergencyStop && (
          <div className="bg-rose-600 text-white px-4 py-2 text-xs font-medium flex items-center gap-2">
            <ShieldAlert className="h-4 w-4" />
            EMERGENCY STOP ACTIVE — All autonomous campaign and publishing actions are halted.
          </div>
        )}
        <header className="h-14 border-b border-slate-200 dark:border-slate-800 px-6 flex items-center justify-between bg-white/80 dark:bg-slate-900/40 backdrop-blur">
          <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-2">
            <Calendar className="h-3.5 w-3.5" />
            <span>OBSERVE → UNDERSTAND → PLAN → CREATE → EXECUTE → MONITOR → OPTIMIZE → LEARN</span>
          </div>
        </header>
        <main className="flex-1 p-6 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}
