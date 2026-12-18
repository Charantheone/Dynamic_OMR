import { useEffect, useMemo, useState } from "react";
import type { BackendHealth, InstitutionSettingsBundle } from "@/types/app";
import { api } from "@/services/api";

type Card = { key: string; label: string; value: number | string; note: string };

export function DashboardPage({ health, settings }: { health: BackendHealth | null; settings: InstitutionSettingsBundle | null }) {
  const [summary, setSummary] = useState<any>(null);
  const [exams, setExams] = useState<any[]>([]);
  const [activities, setActivities] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true); setError("");
    try {
      const [s, e, a, p] = await Promise.all([
        api.getDashboardSummary(fromDate || undefined, toDate || undefined),
        api.getDashboardExaminations(),
        api.getDashboardActivities(),
        api.getDashboardProcessingStats(fromDate || undefined, toDate || undefined),
      ]);
      setSummary(s); setExams(e); setActivities(a); setStats(p);
    } catch (err: any) { setError(err.message || "Failed to load dashboard"); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const cards: Card[] = useMemo(() => {
    const c = summary?.cards;
    if (!c) return [];
    const fmt = (v: any) => (v === null || v === undefined ? "—" : v);
    const note = (card: any) => {
      if (!card) return "";
      if (card.lifetime) return "All time";
      if (fromDate || toDate) return `Filtered: ${fmt(card.filtered_value)} / All: ${fmt(card.value)}`;
      return "All time";
    };
    const value = (card: any) => {
      if (!card) return "—";
      if (!card.lifetime && (fromDate || toDate)) return fmt(card.filtered_value);
      return fmt(card.value);
    };
    return [
      { key: "total", label: "Total Examinations", value: value(c.total_examinations), note: note(c.total_examinations) },
      { key: "active", label: "Active Examinations", value: value(c.active_examinations), note: note(c.active_examinations) },
      { key: "students", label: "Registered Students", value: value(c.registered_students), note: note(c.registered_students) },
      { key: "generated", label: "Generated OMR Sheets", value: value(c.generated_omr_sheets), note: note(c.generated_omr_sheets) },
      { key: "scanned", label: "Scanned Sheets", value: value(c.scanned_sheets), note: note(c.scanned_sheets) },
      { key: "evaluated", label: "Evaluated Sheets", value: value(c.evaluated_sheets), note: note(c.evaluated_sheets) },
      { key: "pending", label: "Pending Verification", value: value(c.pending_verification), note: note(c.pending_verification) },
      { key: "failed", label: "Failed / Rejected", value: value(c.failed_rejected), note: note(c.failed_rejected) },
    ];
  }, [summary, fromDate, toDate]);

  const instName = settings?.profile.institution_name?.trim();
  const instLine = [settings?.profile.city, settings?.profile.state].filter(Boolean).join(", ");

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <h1 className="text-2xl font-semibold">Dashboard</h1>
          <p className="text-slate-600 mt-1">{instName ? `${instName}${instLine ? ` • ${instLine}` : ""}` : "Live operational summary from local data."}</p>
        </div>
        <div className="flex items-end gap-2 flex-wrap text-sm">
          <label className="block"><div className="text-xs text-slate-500 mb-1">From</div><input type="date" className="border rounded px-2 py-2" value={fromDate} onChange={e=>setFromDate(e.target.value)} /></label>
          <label className="block"><div className="text-xs text-slate-500 mb-1">To</div><input type="date" className="border rounded px-2 py-2" value={toDate} onChange={e=>setToDate(e.target.value)} /></label>
          <button className="bg-brand-700 text-white rounded px-4 py-2 disabled:opacity-60" onClick={load} disabled={loading}>{loading?"Loading...":"Apply"}</button>
          <button className="border rounded px-3 py-2" onClick={()=>{ setFromDate(""); setToDate(""); setTimeout(load,0); }}>Clear</button>
        </div>
      </div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        {(cards.length ? cards : Array.from({length:8}).map((_,i)=>({key:String(i),label:["Total Examinations","Active Examinations","Registered Students","Generated OMR Sheets","Scanned Sheets","Evaluated Sheets","Pending Verification","Failed / Rejected"][i], value:"—", note:"Loading"}))).map((c) => (
          <div key={c.key} className="bg-white rounded-lg border border-slate-200 p-4">
            <div className="text-sm text-slate-500">{c.label}</div>
            <div className="mt-2 text-2xl font-semibold text-slate-900">{c.value}</div>
            <div className="mt-1 text-xs text-slate-400">{c.note}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-[1.4fr_0.9fr] gap-4">
        <div className="bg-white rounded-lg border border-slate-200 p-5">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-semibold">Recent Examinations</h2>
            <span className="text-xs text-slate-500">Real data</span>
          </div>
          <div className="mt-3 overflow-auto">
            <table className="min-w-full text-sm">
              <thead className="bg-slate-50"><tr>{["Code","Name","Date","Status","Registered","Generated","Evaluated","Eval. Status"].map(h=><th key={h} className="text-left px-3 py-2 border-b whitespace-nowrap">{h}</th>)}</tr></thead>
              <tbody>
                {exams.map((e:any)=>(
                  <tr key={e.id} className="border-b last:border-0">
                    <td className="px-3 py-2 font-mono text-xs">{e.code || "—"}</td>
                    <td className="px-3 py-2">{e.name}</td>
                    <td className="px-3 py-2 whitespace-nowrap">{e.exam_date || "—"}</td>
                    <td className="px-3 py-2">{e.status}</td>
                    <td className="px-3 py-2">{e.registered_students}</td>
                    <td className="px-3 py-2">{e.generated_sheets}</td>
                    <td className="px-3 py-2">{e.evaluated_sheets}</td>
                    <td className="px-3 py-2"><StatusPill value={e.evaluation_status} /></td>
                  </tr>
                ))}
                {!exams.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={8}>No examinations yet. Create one from Examinations.</td></tr>}
              </tbody>
            </table>
          </div>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-5">
          <h2 className="font-semibold">Recent Activity</h2>
          <div className="mt-3 space-y-3 max-h-[360px] overflow-auto">
            {activities.map((a:any)=>(
              <div key={a.id} className="border-b last:border-0 pb-2 last:pb-0">
                <div className="text-sm text-slate-800">{a.message}</div>
                <div className="text-xs text-slate-500 mt-0.5">{a.actor ? `${a.actor} • ` : ""}{a.created_at ? new Date(a.created_at).toLocaleString() : ""}</div>
              </div>
            ))}
            {!activities.length && <div className="text-sm text-slate-500">No activity recorded yet.</div>}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-white rounded-lg border border-slate-200 p-5">
          <h2 className="font-semibold">Processing Overview</h2>
          <div className="mt-4 space-y-3">
            <Bar label="Generated" value={stats?.generated ?? 0} max={Math.max(stats?.generated ?? 0, 1)} color="#2563eb" />
            <Bar label="Scanned" value={stats?.scanned ?? 0} max={Math.max(stats?.generated ?? stats?.scanned ?? 0, 1)} color="#0f766e" />
            <Bar label="Evaluated" value={stats?.evaluated ?? 0} max={Math.max(stats?.generated ?? stats?.evaluated ?? 0, 1)} color="#16a34a" />
            <Bar label="Pending verification" value={stats?.pending_verification ?? 0} max={Math.max(stats?.scanned ?? stats?.pending_verification ?? 0, 1)} color="#d97706" />
            <Bar label="Failed / rejected" value={stats?.failed ?? 0} max={Math.max(stats?.scanned ?? stats?.failed ?? 0, 1)} color="#dc2626" />
            <div className="text-xs text-slate-500 pt-1">Completion (evaluated/generated): {stats?.completion_percent ?? 0}%</div>
          </div>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-5">
          <h2 className="font-semibold">System Status</h2>
          <div className="mt-3 text-sm space-y-2">
            <Row label="Backend" value={health?.status ?? "checking"} />
            <Row label="Database" value={health?.database ?? "—"} />
            <Row label="Service" value={health?.service ?? "—"} />
            <Row label="Version" value={health?.version ?? "—"} />
            <Row label="Last check" value={health?.timestamp ? new Date(health.timestamp).toLocaleString() : "—"} />
            {health?.message ? <Row label="Message" value={health.message} /> : null}
          </div>
          <div className="mt-4 border-t pt-3">
            <div className="text-sm font-medium text-slate-700">Institution</div>
            <div className="mt-2 text-sm text-slate-600 space-y-1">
              <div>{settings?.profile.institution_name || <span className="text-slate-400">No institution profile saved yet. Configure it in Settings.</span>}</div>
              {settings?.profile.affiliated_university ? <div>{settings.profile.affiliated_university}</div> : null}
              {settings?.profile.email || settings?.profile.phone ? <div>{[settings?.profile.phone, settings?.profile.email].filter(Boolean).join(" • ")}</div> : null}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex gap-3">
      <div className="w-28 text-slate-500">{label}</div>
      <div className="text-slate-800 break-all">{value}</div>
    </div>
  );
}

function Bar({ label, value, max, color }: { label: string; value: number; max: number; color: string }) {
  const pct = Math.max(0, Math.min(100, (value / (max || 1)) * 100));
  return (
    <div>
      <div className="flex justify-between text-sm mb-1"><span className="text-slate-600">{label}</span><span className="text-slate-800">{value}</span></div>
      <div className="h-2.5 bg-slate-100 rounded-full overflow-hidden"><div className="h-full rounded-full" style={{ width: `${pct}%`, backgroundColor: color }} /></div>
    </div>
  );
}

function StatusPill({ value }: { value: string }) {
  const styles: Record<string, string> = { completed: "bg-green-100 text-green-700", in_progress: "bg-amber-100 text-amber-700", pending: "bg-slate-100 text-slate-600" };
  const label: Record<string, string> = { completed: "Completed", in_progress: "In progress", pending: "Pending" };
  return <span className={`inline-block px-2 py-0.5 rounded text-xs ${styles[value] || styles.pending}`}>{label[value] || value}</span>;
}
