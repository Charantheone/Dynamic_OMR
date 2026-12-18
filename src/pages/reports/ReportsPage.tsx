import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { Exam } from "@/types/app";

export function ReportsPage() {
  const [exams, setExams] = useState<Exam[]>([]); const [examId, setExamId] = useState(""); const [analytics, setAnalytics] = useState<any>(null); const [calibration, setCalibration] = useState<any>(null);
  const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);

  const load = async (eid:string) => { if(!eid) return; const [a,c] = await Promise.all([api.getAnalytics(eid), api.getCalibration(eid)]); setAnalytics(a); setCalibration(c); };
  useEffect(()=>{ api.listExams().then(ex=>{ setExams(ex); if(ex[0]) setExamId(ex[0].id); }).catch((e:any)=>setError(e.message)); },[]);
  useEffect(()=>{ if(examId) load(examId).catch((e:any)=>setError(e.message)); },[examId]);
  const exportFile = async (format:"xlsx"|"pdf") => { setBusy(true); setError(""); setMsg(""); try { const r = await api.exportResults(examId, format); if (r) setMsg(`Saved ${format.toUpperCase()} report to ${r.path}`); } catch(e:any){ setError(e.message); } finally { setBusy(false); } };

  const bands = analytics?.grade_bands || {};
  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">Reports</h1><p className="text-slate-600 text-sm">Analytics, calibration hints, and Excel/PDF exports.</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}
      <div className="bg-white border border-slate-200 rounded p-4 flex gap-3 flex-wrap items-end">
        <label className="text-sm block"><span>Exam</span><select className="mt-1 border rounded px-3 py-2 min-w-[260px]" value={examId} onChange={e=>setExamId(e.target.value)}>{exams.map(x=><option key={x.id} value={x.id}>{x.code} - {x.name}</option>)}</select></label>
        <button className="border rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy||!examId} onClick={()=>exportFile("xlsx")}>Export XLSX</button>
        <button className="border rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy||!examId} onClick={()=>exportFile("pdf")}>Export PDF</button>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
        {[ ["Average %", analytics?.average_percentage ?? 0], ["Pass count", analytics?.pass_count ?? 0], ["Needs review pages", calibration?.pages_needing_review ?? 0], ["Low-confidence responses", calibration?.low_confidence_responses ?? 0] ].map(([l,v])=>(<div key={String(l)} className="bg-white border border-slate-200 rounded p-3"><div className="text-xs text-slate-500">{l}</div><div className="text-lg font-semibold">{String(v)}</div></div>))}
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded p-4">
          <div className="font-medium text-sm mb-2">Grade distribution</div>
          <div className="space-y-2 text-sm">{Object.entries(bands).map(([k,v])=>(<div key={k} className="flex items-center gap-2"><span className="w-24 text-slate-500">{k.replace("_","-")}%</span><div className="flex-1 bg-slate-100 rounded h-3"><div className="bg-brand-700 h-3 rounded" style={{width:`${analytics?.evaluated_pages?Math.round((Number(v)/analytics.evaluated_pages)*100):0}%`}}/></div><span className="w-8 text-right">{String(v)}</span></div>))}{!Object.keys(bands).length && <div className="text-slate-500 text-sm">No data.</div>}</div>
        </div>
        <div className="bg-white border border-slate-200 rounded p-4">
          <div className="font-medium text-sm mb-2">Calibration / quality hints</div>
          {(calibration?.suggestions||[]).length ? <ul className="list-disc pl-5 space-y-1 text-sm text-slate-700">{calibration.suggestions.map((s:string,i:number)=><li key={i}>{s}</li>)}</ul> : <div className="text-sm text-slate-500">No warnings. Scanned: {calibration?.pages_scanned ?? 0}.</div>}
        </div>
      </div>
      <div className="bg-white border border-slate-200 rounded overflow-auto">
        <div className="px-3 py-2 border-b font-medium text-sm">Question difficulty / quality</div>
        <table className="min-w-full text-sm"><thead className="bg-slate-50"><tr>{["Q","Key","Accuracy","Blank %","Multiple %","Avg confidence","Flag"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
          <tbody>{(analytics?.questions||[]).map((q:any)=>(<tr key={q.question_number} className="border-b last:border-0"><td className="px-3 py-2">{q.question_number}</td><td className="px-3 py-2">{q.correct_option}</td><td className="px-3 py-2">{q.accuracy}%</td><td className="px-3 py-2">{q.blank_rate}%</td><td className="px-3 py-2">{q.multiple_rate}%</td><td className="px-3 py-2">{Math.round((q.average_confidence||0)*100)}%</td><td className="px-3 py-2">{q.needs_review ? <span className="text-amber-700">review</span> : "ok"}</td></tr>))}{!(analytics?.questions||[]).length && <tr><td className="px-3 py-6 text-slate-500" colSpan={7}>No question stats.</td></tr>}</tbody>
        </table>
      </div>
    </div>
  );
}
