import { useState } from "react";
import { api, setSessionToken } from "@/services/api";
import type { User } from "@/types/app";

export function LoginPage({ onLoggedIn }: { onLoggedIn: (user: User) => void }) {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true); setError("");
    try {
      const res = await api.login(username, password);
      setSessionToken(res.access_token);
      onLoggedIn(res.user);
    } catch (err: any) {
      setError(err?.message || "Login failed");
    } finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 p-6">
      <form onSubmit={submit} className="w-full max-w-md bg-white border border-slate-200 rounded-lg p-6 shadow-sm">
        <h1 className="text-xl font-semibold">Sign in</h1>
        <p className="text-sm text-slate-600 mt-1">Dynamic OMR Evaluation System (local)</p>
        <label className="block mt-4 text-sm">Username
          <input className="mt-1 w-full border rounded px-3 py-2" value={username} onChange={e => setUsername(e.target.value)} />
        </label>
        <label className="block mt-3 text-sm">Password
          <input type="password" className="mt-1 w-full border rounded px-3 py-2" value={password} onChange={e => setPassword(e.target.value)} />
        </label>
        {error && <div className="mt-3 text-sm text-red-600">{error}</div>}
        <button disabled={loading} className="mt-5 w-full bg-brand-700 text-white rounded px-3 py-2 disabled:opacity-60">{loading ? "Signing in..." : "Sign in"}</button>
        <p className="mt-3 text-xs text-slate-500">Default dev admin: admin / admin123 (change after setup).</p>
      </form>
    </div>
  );
}
