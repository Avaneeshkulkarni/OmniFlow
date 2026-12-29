import { create } from "zustand";
import { persist } from "zustand/middleware";

interface AppState {
  token: string | null;
  activeOrgId: string | null;
  activeBusinessId: string | null;
  theme: "dark" | "light";
  setToken: (token: string | null) => void;
  setActiveOrgId: (orgId: string | null) => void;
  setActiveBusinessId: (businessId: string | null) => void;
  toggleTheme: () => void;
  logout: () => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      token: null,
      activeOrgId: null,
      activeBusinessId: null,
      theme: "dark",
      setToken: (token) => set({ token }),
      setActiveOrgId: (activeOrgId) => set({ activeOrgId }),
      setActiveBusinessId: (activeBusinessId) => set({ activeBusinessId }),
      toggleTheme: () =>
        set((state) => {
          const next = state.theme === "dark" ? "light" : "dark";
          document.documentElement.classList.toggle("dark", next === "dark");
          return { theme: next };
        }),
      logout: () => set({ token: null, activeOrgId: null, activeBusinessId: null }),
    }),
    { name: "omniflow-store" }
  )
);
