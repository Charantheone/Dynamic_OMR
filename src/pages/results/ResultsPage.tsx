import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { Exam } from "@/types/app";

export function ResultsPage() {
  const [exams, setExams] = useState<Exam[]>([]); const [examId, setExamId] = useState(""); const [results, setResults] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null); const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);

  const load = async (eid: string) => { if(!eid) return; const [r,a] = await Promise.all([api.listResults(eid), api.getAnalytics(eid)]); setResults(r); setAnalytics(a); };
  useEffect(()=>{ api.listExams().then(ex=>{ setExams(ex); if(ex[0]) setExamId(ex[0].id); }).catch((e:any)=>setError(e.message)); },[]);
  useEffect(()=>{ if(examId) load(examId).catch((e:any)=>setError(e.message)); },[examId]);

  const exportFile = async (format:"xlsx"|"pdf") => { setBusy(true); setError(""); setMsg(""); try { const r = await api.exportResults(examId, format); if (r) setMsg(`Exported ${format.toUpperCase()} to ${r.path}`); } catch(e:any){ setError(e.message); } finally { setBusy(false); } };

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">Results</h1><p className="text-slate-600 text-sm">View examination-wise evaluation results and export files.</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}
      <div className="bg-white border border-slate-200 rounded p-4 flex gap-3 flex-wrap items-end">
        <label className="text-sm block"><span>Exam</span><select className="mt-1 border rounded px-3 py-2 min-w-[260px]" value={examId} onChange={e=>setExamId(e.target.value)}>{exams.map(x=><option key={x.id} value={x.id}>{x.code} - {x.name}</option>)}</select></label>
        <button className="border rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy||!examId} onClick={()=>exportFile("xlsx")}>Export XLSX</button>
        <button className="border rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy||!examId} onClick={()=>exportFile("pdf")}>Export PDF</button>
        <button className="border rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy||!examId} onClick={()=>load(examId)}>Refresh</button>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3 text-sm">
        {[ ["Evaluated", analytics?.evaluated_pages ?? 0], ["Average", `${analytics?.average_percentage ?? 0}%`], ["Highest", `${analytics?.highest_percentage ?? 0}%`], ["Lowest", `${analytics?.lowest_percentage ?? 0}%`], ["Pass", `${analytics?.pass_count ?? 0}/${analytics?.evaluated_pages ?? 0}`] ].map(([l,v])=>(<div key={String(l)} className="bg-white border border-slate-200 rounded p-3"><div className="text-xs text-slate-500">{l}</div><div className="text-lg font-semibold">{String(v)}</div></div>))}
      </div>
      <div className="bg-white border border-slate-200 rounded overflow-auto">
        <table className="min-w-full text-sm"><thead className="bg-slate-50"><tr>{["Page","Score","%","Correct","Wrong","Blank","Multiple","Evaluated"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
          <tbody>{results.map(r=>{ const pct = r.max_score ? Math.round((r.score/r.max_score)*10000)/100 : 0; return (<tr key={r.id} className="border-b last:border-0"><td className="px-3 py-2 font-mono text-xs">{r.scan_page_id.slice(0,8)}</td><td className="px-3 py-2">{r.score}/{r.max_score}</td><td className="px-3 py-2">{pct}%</td><td className="px-3 py-2">{r.correct}</td><td className="px-3 py-2">{r.wrong}</td><td className="px-3 py-2">{r.blank}</td><td className="px-3 py-2">{r.multiple}</td><td className="px-3 py-2 whitespace-nowrap">{new Date(r.created_at).toLocaleString()}</td></tr>); })}{!results.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={8}>No results.</td></tr>}</tbody>
        </table>
      </div>
    </div>
  );
}
