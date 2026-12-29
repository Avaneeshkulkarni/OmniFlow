import { FormEvent, useState } from "react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";

export function AuthPage() {
  const setToken = useAppStore((s) => s.setToken);
  const [mode, setMode] = useState<"login" | "register">("register");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [orgName, setOrgName] = useState("");
  const [isAgency, setIsAgency] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res =
        mode === "register"
          ? await api.register({
              email,
              password,
              full_name: fullName,
              organization_name: orgName,
              is_agency: isAgency,
            })
          : await api.login({ email, password });
      setToken(res.access_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-950 text-slate-100 p-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/80 p-6 shadow-xl">
        <div className="mb-6">
          <h1 className="text-xl font-bold tracking-tight">OmniFlow (MetaOS)</h1>
          <p className="text-sm text-slate-400 mt-1">
            {mode === "register"
              ? "Create your organization workspace"
              : "Sign in to your autonomous marketing control room"}
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Full Name</label>
                <input
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
                  placeholder="Avaneesh Kulkarni"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">
                  Organization / Agency Name
                </label>
                <input
                  required
                  value={orgName}
                  onChange={(e) => setOrgName(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
                  placeholder="Acme Commerce"
                />
              </div>
              <label className="flex items-center gap-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={isAgency}
                  onChange={(e) => setIsAgency(e.target.checked)}
                />
                This is a marketing agency managing multiple clients
              </label>
            </>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              placeholder="you@company.com"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
              placeholder="Minimum 8 characters"
            />
          </div>

          {error && <p className="text-xs text-rose-400">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-indigo-600 hover:bg-indigo-500 py-2.5 text-sm font-medium text-white disabled:opacity-50"
          >
            {loading ? "Please wait..." : mode === "register" ? "Create Workspace" : "Sign In"}
          </button>
        </form>

        <div className="mt-4 text-center text-xs text-slate-400">
          {mode === "register" ? (
            <button type="button" onClick={() => setMode("login")} className="underline">
              Already have an account? Sign in
            </button>
          ) : (
            <button type="button" onClick={() => setMode("register")} className="underline">
              Need a workspace? Register organization
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
