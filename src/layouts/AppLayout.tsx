import { NavLink, Outlet } from "react-router-dom";
import type { User, InstitutionSettingsBundle } from "@/types/app";

const nav = [
  ["Dashboard", "/"],
  ["Examinations", "/examinations"],
  ["Students", "/students"],
  ["OMR Templates", "/templates"],
  ["Generate OMR", "/generate"],
  ["Answer Keys", "/answer-keys"],
  ["Scan Management", "/scans"],
  ["OMR Evaluation", "/evaluation"],
  ["Manual Verification", "/verification"],
  ["Results", "/results"],
  ["Reports", "/reports"],
  ["Settings", "/settings"]
] as const;


export function AppLayout(props: { healthStatus: string; healthMessage?: string; user: User | null; onLogout: () => void; settings: InstitutionSettingsBundle | null; logoDataUrl?: string | null }) {
  const name = props.settings?.profile.institution_name?.trim() || "Dynamic OMR Evaluation";
  const short = props.settings?.profile.short_name?.trim() || "OMR Evaluation Console";
  const primary = props.settings?.branding.primary_color || "#1e3a8a";
  return (
    <div className="min-h-screen flex bg-slate-100 text-slate-900">
      <aside className="sticky top-0 flex h-screen w-64 shrink-0 flex-col text-white" style={{ backgroundColor: primary }}>

        <div className="px-5 py-5 border-b border-white/10">
          <div className="flex items-center gap-3">
            {props.settings?.branding.show_logo && props.logoDataUrl ? (
              <img src={props.logoDataUrl} alt="Logo" className="w-10 h-10 object-contain bg-white/10 rounded" />
            ) : (
              <div className="w-10 h-10 rounded bg-white/10 flex items-center justify-center text-xs font-semibold">{(props.settings?.profile.short_name || "OMR").slice(0,3).toUpperCase()}</div>
            )}
            <div className="min-w-0">
              <div className="text-xs uppercase tracking-widest text-blue-100/90">Windows Desktop</div>
              <div className="text-sm font-semibold leading-tight mt-1 break-words">{name}</div>
            </div>
          </div>
        </div>
        <nav className="min-h-0 flex-1 space-y-1 overflow-y-auto p-3">

          {nav.map(([label, to]) => (
            <NavLink key={to} to={to} end={to === "/"}
              className={({ isActive }) => `block rounded px-3 py-2 text-sm ${isActive ? "bg-white/15 text-white" : "text-blue-100 hover:bg-white/10"}`}>
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="shrink-0 border-t border-white/10 p-4 text-xs text-blue-100/90">

          <div>{props.user ? `${props.user.username} (${props.user.role})` : "Not signed in"}</div>
          {props.user && <button onClick={props.onLogout} className="mt-2 text-blue-50 underline">Logout</button>}
        </div>
      </aside>
      <div className="flex-1 min-w-0">
        <header className="h-14 bg-white border-b border-slate-200 px-6 flex items-center justify-between gap-4">
          <div className="min-w-0">
            <div className="font-medium truncate">{short}</div>
            {props.settings?.profile.tagline ? <div className="text-xs text-slate-500 truncate">{props.settings.profile.tagline}</div> : null}
          </div>
          <div className="flex items-center gap-2 text-sm shrink-0">
            <span className={`inline-block w-2.5 h-2.5 rounded-full ${props.healthStatus === "ok" ? "bg-green-500" : props.healthStatus === "checking" ? "bg-amber-400" : "bg-red-500"}`} />
            <span className="text-slate-600">Backend: {props.healthStatus}</span>
            {props.healthMessage ? <span className="text-slate-400 max-w-[320px] truncate" title={props.healthMessage}>({props.healthMessage})</span> : null}
          </div>
        </header>
        <main className="p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
