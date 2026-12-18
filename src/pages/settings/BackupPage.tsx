import { useEffect, useState } from "react";
import { api } from "@/services/api";

export function BackupPage() {
  const [items, setItems] = useState<any[]>([]);
  const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  const [includeExams, setIncludeExams] = useState(true); const [includeConfig, setIncludeConfig] = useState(true); const [note, setNote] = useState("");

  const load = async () => setItems(await api.listBackups());
  useEffect(()=>{ load().catch((e:any)=>setError(e.message)); }, []);

  const run = async (fn: () => Promise<any>, ok: string) => {
    setError(""); setMsg(""); setBusy(true);
    try { const r = await fn(); if (r !== null) { await load(); setMsg(ok); } }
    catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">Backup & Restore</h1><p className="text-slate-600 text-sm">Create validated local backups of the database and exam files, download ZIP archives, and restore safely.</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}

      <div className="bg-white border border-slate-200 rounded p-4 space-y-3">
        <div className="font-medium text-sm">Create backup</div>
        <div className="flex gap-4 flex-wrap text-sm">
          <label className="flex items-center gap-2"><input type="checkbox" checked={includeExams} onChange={e=>setIncludeExams(e.target.checked)} /> Include exam files</label>
          <label className="flex items-center gap-2"><input type="checkbox" checked={includeConfig} onChange={e=>setIncludeConfig(e.target.checked)} /> Include config</label>
          <input className="border rounded px-3 py-2 flex-1 min-w-[220px]" placeholder="Note (optional)" value={note} onChange={e=>setNote(e.target.value)} />
          <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy} onClick={()=>run(()=>api.createBackup({ include_exams: includeExams, include_config: includeConfig, note }), "Backup created.")}>{busy?"Working...":"Create Backup"}</button>
          <button className="border rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy} onClick={()=>run(()=>api.restoreBackupUpload(), "Backup restored. Restart the app if data looks stale.")}>Restore From ZIP</button>
        </div>
        <div className="text-xs text-slate-500">Restore creates an automatic pre-restore backup first. After restore, restart the desktop app to ensure all services reload the restored database.</div>
      </div>

      <div className="bg-white border border-slate-200 rounded overflow-auto">
        <div className="px-3 py-2 border-b font-medium text-sm">Available backups</div>
        <table className="min-w-full text-sm"><thead className="bg-slate-50"><tr>{["Name","Size","Modified","Includes","Actions"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
          <tbody>{items.map((b:any)=>(<tr key={b.path} className="border-b last:border-0"><td className="px-3 py-2 font-mono text-xs">{b.name}</td><td className="px-3 py-2">{Math.round((b.size_bytes||0)/1024)} KB</td><td className="px-3 py-2 whitespace-nowrap">{b.modified_at ? new Date(b.modified_at).toLocaleString() : ""}</td><td className="px-3 py-2 text-xs">{b.manifest?.includes ? Object.entries(b.manifest.includes).filter(([,v])=>v).map(([k])=>k).join(", ") : "-"}</td><td className="px-3 py-2"><div className="flex gap-2 flex-wrap"><button className="border rounded px-2 py-1 text-xs" disabled={busy} onClick={()=>run(()=>api.validateBackup(b.path), `Backup validated: ${b.name}`)}>Validate</button><button className="border rounded px-2 py-1 text-xs" disabled={busy} onClick={()=>run(()=>api.downloadBackup(b.path, b.name), "Backup downloaded.")}>Download</button><button className="border rounded px-2 py-1 text-xs text-red-700" disabled={busy} onClick={()=>{ if(confirm(`Restore ${b.name}? A pre-restore backup will be created first.`)) run(()=>api.restoreBackup(b.path), "Backup restored. Restart the app if data looks stale."); }}>Restore</button></div></td></tr>))}{!items.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={5}>No backups found.</td></tr>}</tbody>
        </table>
      </div>
    </div>
  );
}
