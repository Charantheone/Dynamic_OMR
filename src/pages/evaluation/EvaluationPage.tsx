import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { Exam } from "@/types/app";

export function EvaluationPage() {
  const [exams, setExams] = useState<Exam[]>([]); const [examId, setExamId] = useState(""); const [batches, setBatches] = useState<any[]>([]);
  const [batchId, setBatchId] = useState(""); const [pages, setPages] = useState<any[]>([]); const [pageId, setPageId] = useState("");
  const [keys, setKeys] = useState<any[]>([]); const [keyId, setKeyId] = useState(""); const [results, setResults] = useState<any[]>([]);
  const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);

  const loadExamData = async (eid: string) => {
    if (!eid) return;
    const [b, k, r] = await Promise.all([api.listScanBatches(eid), api.listAnswerKeys(eid), api.listResults(eid)]);
    setBatches(b); setKeys(k); setResults(r);
    if (b[0]) setBatchId(b[0].id); else { setBatchId(""); setPages([]); setPageId(""); }
    if (k[0]) setKeyId(k[0].id);
  };
  const loadPages = async (bid: string) => { if (!bid) { setPages([]); setPageId(""); return; } const p = await api.listScanPages(bid); setPages(p); if (p[0]) setPageId(p[0].id); };
  useEffect(()=>{ api.listExams().then(ex=>{ setExams(ex); if(ex[0]) setExamId(ex[0].id); }).catch((e:any)=>setError(e.message)); },[]);
  useEffect(()=>{ if(examId) loadExamData(examId).catch((e:any)=>setError(e.message)); },[examId]);
  useEffect(()=>{ if(batchId) loadPages(batchId).catch((e:any)=>setError(e.message)); },[batchId]);

  const run = async (fn: ()=>Promise<any>, ok: string) => { setBusy(true); setError(""); setMsg(""); try { await fn(); await loadExamData(examId); if (batchId) await loadPages(batchId); setMsg(ok); } catch(e:any){ setError(e.message); } finally { setBusy(false); } };

  const scoreBatch = async () => {
    if (!batchId || !keyId) return;
    await run(async () => {
      const p = await api.listScanPages(batchId);
      let ok=0, fail=0;
      for (const pg of p) { try { await api.scorePage({ scan_page_id: pg.id, answer_key_id: keyId }); ok++; } catch { fail++; } }
      setMsg(`Scored ${ok} page(s)${fail?`, failed ${fail}`:""}.`);
      return null;
    }, "Scoring completed.");
  };

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">OMR Evaluation</h1><p className="text-slate-600 text-sm">Process scans and score pages using a selected answer key.</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}
      <div className="bg-white border border-slate-200 rounded p-4 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <label className="text-sm block md:col-span-2"><span>Exam</span><select className="mt-1 w-full border rounded px-3 py-2" value={examId} onChange={e=>setExamId(e.target.value)}>{exams.map(x=><option key={x.id} value={x.id}>{x.code} - {x.name}</option>)}</select></label>
        <label className="text-sm block"><span>Batch</span><select className="mt-1 w-full border rounded px-3 py-2" value={batchId} onChange={e=>setBatchId(e.target.value)}><option value="">Select batch</option>{batches.map(b=><option key={b.id} value={b.id}>{b.name} ({b.status})</option>)}</select></label>
        <label className="text-sm block"><span>Answer Key</span><select className="mt-1 w-full border rounded px-3 py-2" value={keyId} onChange={e=>setKeyId(e.target.value)}><option value="">Select key</option>{keys.map(k=><option key={k.id} value={k.id}>{k.name}</option>)}</select></label>
        <label className="text-sm block md:col-span-2"><span>Page</span><select className="mt-1 w-full border rounded px-3 py-2" value={pageId} onChange={e=>setPageId(e.target.value)}><option value="">Select page</option>{pages.map(p=><option key={p.id} value={p.id}>#{p.page_number} - {p.status} {p.sheet_code_detected?`- ${p.sheet_code_detected}`:""}</option>)}</select></label>
        <div className="md:col-span-2 flex gap-2 flex-wrap">
          <button className="border rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy||!batchId} onClick={()=>run(()=>api.processScanBatch(batchId),"Batch processed.")}>{busy?"Working...":"Process Batch"}</button>
          <button className="border rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy||!pageId||!keyId} onClick={()=>run(()=>api.scorePage({scan_page_id:pageId,answer_key_id:keyId}),"Page scored.")}>Score Selected Page</button>
          <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy||!batchId||!keyId} onClick={scoreBatch}>Score Whole Batch</button>
        </div>
      </div>
      <div className="bg-white border border-slate-200 rounded overflow-auto">
        <div className="px-3 py-2 border-b font-medium text-sm">Recent evaluation results</div>
        <table className="min-w-full text-sm"><thead className="bg-slate-50"><tr>{["Page","Score","Correct","Wrong","Blank","Multiple","When"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
          <tbody>{results.map(r=>(<tr key={r.id} className="border-b last:border-0"><td className="px-3 py-2 font-mono text-xs">{r.scan_page_id.slice(0,8)}</td><td className="px-3 py-2">{r.score}/{r.max_score}</td><td className="px-3 py-2">{r.correct}</td><td className="px-3 py-2">{r.wrong}</td><td className="px-3 py-2">{r.blank}</td><td className="px-3 py-2">{r.multiple}</td><td className="px-3 py-2 whitespace-nowrap">{new Date(r.created_at).toLocaleString()}</td></tr>))}{!results.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={7}>No evaluation results.</td></tr>}</tbody>
        </table>
      </div>
    </div>
  );
}
