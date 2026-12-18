import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { Exam } from "@/types/app";

export function ScanPage() {
  const [exams, setExams] = useState<Exam[]>([]);
  const [examId, setExamId] = useState("");
  const [batches, setBatches] = useState<any[]>([]);
  const [selectedBatch, setSelectedBatch] = useState("");
  const [pages, setPages] = useState<any[]>([]);
  const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);
  const [answerKeys, setAnswerKeys] = useState<any[]>([]); const [answerKeyId, setAnswerKeyId] = useState(""); const [answerText, setAnswerText] = useState("");
  const [selectedPage, setSelectedPage] = useState(""); const [responses, setResponses] = useState<any[]>([]); const [results, setResults] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null); const [calibration, setCalibration] = useState<any>(null);
  const [pageImage, setPageImage] = useState<any>(null); const [imageVariant, setImageVariant] = useState<"processed" | "original">("processed"); const [thresholds, setThresholds] = useState<any>(null);

  const loadExams = async () => { const ex = await api.listExams(); setExams(ex); if(!examId && ex[0]) setExamId(ex[0].id); };
  const loadBatches = async (eid: string) => { if(!eid) return; const b = await api.listScanBatches(eid); setBatches(b); if(b[0]) setSelectedBatch(b[0].id); else { setSelectedBatch(""); setPages([]);} };
  const loadPages = async (bid: string) => { if(!bid) return; const p = await api.listScanPages(bid); setPages(p); if(p[0]) setSelectedPage(p[0].id); else { setSelectedPage(""); setResponses([]);} };
  const loadEval = async (eid: string) => { if(!eid) return; const [ks, rs, an, cal, th] = await Promise.all([api.listAnswerKeys(eid), api.listResults(eid), api.getAnalytics(eid), api.getCalibration(eid), api.getCalibrationThresholds()]); setAnswerKeys(ks); setResults(rs); setAnalytics(an); setCalibration(cal); setThresholds(th); if(ks[0]) setAnswerKeyId(ks[0].id); };
  useEffect(()=>{ loadExams().catch((e:any)=>setError(e.message)); }, []);
  useEffect(()=>{ if(examId) { loadBatches(examId).catch((e:any)=>setError(e.message)); loadEval(examId).catch((e:any)=>setError(e.message)); } }, [examId]);
  useEffect(()=>{ if(selectedBatch) loadPages(selectedBatch).catch((e:any)=>setError(e.message)); }, [selectedBatch]);
  useEffect(()=>{ if(selectedPage) api.getScanPageResponses(selectedPage).then(setResponses).catch((e:any)=>setError(e.message)); }, [selectedPage]);
  useEffect(()=>{ if(selectedPage) api.getScanPageImage(selectedPage, imageVariant).then(setPageImage).catch((e:any)=>{ setPageImage(null); setError(e.message); }); }, [selectedPage, imageVariant]);

  const upload = async () => {
    setError(""); setMsg(""); setBusy(true);
    try { const r = await api.uploadScan(examId); if(r){ setMsg(`Uploaded batch ${r.id.slice(0,8)}... (${r.total_pages} page(s)).`); await loadBatches(examId); setSelectedBatch(r.id); } }
    catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };
  const process = async () => {
    if(!selectedBatch) return; setError(""); setMsg(""); setBusy(true);
    try { const r = await api.processScanBatch(selectedBatch); setMsg(`Processed: ${r.processed}/${r.total}, failed: ${r.failed}.`); await loadBatches(examId); await loadPages(selectedBatch); }
    catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };
  const createKey = async () => {
    if(!examId || !answerText.trim()) return; setError(""); setMsg(""); setBusy(true);
    try {
      const items = answerText.split(/[,\s]+/).filter(Boolean).map((v,i)=>({ question_number:i+1, correct_option:v.toUpperCase().slice(0,1), marks:1 }));
      const r = await api.createAnswerKey({ exam_id: examId, name: `Answer Key ${new Date().toLocaleString()}`, items });
      setMsg(`Answer key created (${items.length} answers).`); await loadEval(examId); setAnswerKeyId(r.id);
    } catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };
  const score = async () => {
    if(!selectedPage || !answerKeyId) return; setError(""); setMsg(""); setBusy(true);
    try { const r = await api.scorePage({ scan_page_id: selectedPage, answer_key_id: answerKeyId }); setMsg(`Score: ${r.score}/${r.max_score} (correct ${r.correct}, wrong ${r.wrong}, blank ${r.blank}, multiple ${r.multiple}).`); await loadEval(examId); }
    catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };
  const patchResponse = async (id: string, payload: any) => {
    setError(""); setMsg(""); setBusy(true);
    try { const updated = await api.patchScanResponse(id, payload); setResponses(await api.getScanPageResponses(selectedPage)); await loadEval(examId); setMsg(updated.rescore ? `Response updated and rescored (${updated.rescore.score}/${updated.rescore.max_score}).` : "Response updated."); }
    catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };
  const exportResults = async (format: "xlsx" | "pdf") => {
    setError(""); setMsg(""); setBusy(true);
    try { const saved = await api.exportResults(examId, format); if (saved) setMsg(`Results exported as ${format.toUpperCase()}.`); }
    catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };
  const calibrate = async () => {
    if(!selectedPage) return; setError(""); setMsg(""); setBusy(true);
    try { const r = await api.analyzeCalibration({ scan_page_id: selectedPage, exam_id: examId }); setMsg(`Calibrated thresholds: filled ${r.thresholds.filled_thr}, secondary ${r.thresholds.second_thr}.`); await loadEval(examId); }
    catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">Scan Management</h1><p className="text-slate-600 text-sm">Upload scans (PDF/JPG/PNG), preprocess/align, detect bubbles/QR, create answer keys, and score pages.</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}

      <div className="bg-white border border-slate-200 rounded p-4 flex gap-3 flex-wrap items-end">
        <label className="text-sm block"><span>Exam</span><select className="mt-1 border rounded px-3 py-2 min-w-[260px]" value={examId} onChange={e=>setExamId(e.target.value)}>{exams.map(x=><option key={x.id} value={x.id}>{x.code} - {x.name}</option>)}</select></label>
        <button className="border rounded px-4 py-2 text-sm" disabled={busy || !examId} onClick={upload}>Upload Scan (PDF/Image)</button>
        <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy || !selectedBatch} onClick={process}>{busy?"Working...":"Process Selected Batch"}</button>
      </div>

      <div className="bg-white border border-slate-200 rounded p-4 flex gap-3 flex-wrap items-end">
        <label className="text-sm block flex-1 min-w-[280px]"><span>Answer key (e.g. A B C D A...)</span><input className="mt-1 border rounded px-3 py-2 w-full" value={answerText} onChange={e=>setAnswerText(e.target.value)} /></label>
        <button className="border rounded px-4 py-2 text-sm" disabled={busy || !examId || !answerText.trim()} onClick={createKey}>Create Answer Key</button>
        <label className="text-sm block"><span>Use answer key</span><select className="mt-1 border rounded px-3 py-2 min-w-[220px]" value={answerKeyId} onChange={e=>setAnswerKeyId(e.target.value)}>{answerKeys.map(k=><option key={k.id} value={k.id}>{k.name}</option>)}</select></label>
        <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy || !selectedPage || !answerKeyId} onClick={score}>{busy?"Working...":"Score Selected Page"}</button>
        <button className="border rounded px-4 py-2 text-sm" disabled={busy || !examId} onClick={()=>exportResults("xlsx")}>Export Results XLSX</button>
        <button className="border rounded px-4 py-2 text-sm" disabled={busy || !examId} onClick={()=>exportResults("pdf")}>Export Results PDF</button>
        <button className="border rounded px-4 py-2 text-sm" disabled={busy || !selectedPage} onClick={calibrate}>Calibrate From Selected Page</button>
        <span className="text-xs text-slate-500">Thresholds: filled {thresholds?.thresholds?.filled_thr ?? "-"} / secondary {thresholds?.thresholds?.second_thr ?? "-"}</span>
      </div>

      <div className="bg-white border border-slate-200 rounded p-4">
        <div className="flex items-center justify-between mb-2">
          <div className="font-medium text-sm">Page preview</div>
          <select className="border rounded px-2 py-1 text-xs" value={imageVariant} onChange={e=>setImageVariant(e.target.value as "processed" | "original")}><option value="processed">Processed</option><option value="original">Original</option></select>
        </div>
        <div className="flex justify-center bg-slate-50 rounded p-2 min-h-[180px]">
          {pageImage ? <img className="max-h-[420px] object-contain" src={`data:${pageImage.mime};base64,${pageImage.content_base64}`} alt={pageImage.filename} /> : <span className="text-xs text-slate-500 self-center">No preview available for the selected page.</span>}
        </div>
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded overflow-auto">
          <div className="px-3 py-2 border-b font-medium text-sm">Batches</div>
          <table className="min-w-full text-sm"><thead className="bg-slate-50"><tr>{["Name","Status","Pages","Processed","Failed","Created"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
            <tbody>{batches.map(b=>(<tr key={b.id} className={`border-b last:border-0 cursor-pointer ${selectedBatch===b.id?"bg-blue-50":""}`} onClick={()=>setSelectedBatch(b.id)}><td className="px-3 py-2">{b.name}</td><td className="px-3 py-2">{b.status}</td><td className="px-3 py-2">{b.total_pages}</td><td className="px-3 py-2">{b.processed_pages}</td><td className="px-3 py-2">{b.failed_pages}</td><td className="px-3 py-2 whitespace-nowrap">{new Date(b.created_at).toLocaleString()}</td></tr>))}{!batches.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={6}>No scan batches.</td></tr>}</tbody>
          </table>
        </div>
        <div className="bg-white border border-slate-200 rounded overflow-auto">
          <div className="px-3 py-2 border-b font-medium text-sm">Pages</div>
          <table className="min-w-full text-sm"><thead className="bg-slate-50"><tr>{["#","Status","QR/Sheet Code","Error","Original"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
            <tbody>{pages.map(p=>(<tr key={p.id} className={`border-b last:border-0 cursor-pointer ${selectedPage===p.id?"bg-blue-50":""}`} onClick={()=>setSelectedPage(p.id)}><td className="px-3 py-2">{p.page_number}</td><td className="px-3 py-2">{p.status}</td><td className="px-3 py-2 font-mono text-xs">{p.sheet_code_detected || "-"}</td><td className="px-3 py-2 text-xs text-red-700">{p.error_message || ""}</td><td className="px-3 py-2 text-xs text-slate-500 max-w-[260px] truncate" title={p.original_path}>{p.original_path}</td></tr>))}{!pages.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={5}>No pages.</td></tr>}</tbody>
          </table>
        </div>
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded p-4">
          <div className="font-medium text-sm mb-2">Detected responses (selected page)</div>
          <div className="text-xs flex flex-wrap gap-2 max-h-64 overflow-auto">{responses.map(r=>(<div key={r.id} className="border rounded px-2 py-1 flex items-center gap-1">Q{r.question_number}:<select className="border rounded text-xs" value={r.is_blank?"BLANK":r.is_multiple?"MULTI":(r.selected_option||"?")} disabled={busy} onChange={e=>{const v=e.target.value; if(v==="BLANK") patchResponse(r.id,{is_blank:true,is_multiple:false}); else if(v==="MULTI") patchResponse(r.id,{is_multiple:true,is_blank:false}); else patchResponse(r.id,{selected_option:v,is_blank:false,is_multiple:false});}}><option value="?">?</option>{["A","B","C","D","E"].map(x=><option key={x} value={x}>{x}</option>)}<option value="MULTI">MULTI</option><option value="BLANK">BLANK</option></select><span className="text-slate-400">({Math.round(r.confidence*100)}%)</span></div>))}{!responses.length && <span className="text-slate-500">No responses detected. Process a batch with a template/answer key context.</span>}</div>
        </div>
        <div className="bg-white border border-slate-200 rounded p-4">
          <div className="font-medium text-sm mb-2">Evaluation results</div>
          <div className="text-xs space-y-1 max-h-48 overflow-auto">{results.map(r=>(<div key={r.id} className="border-b last:border-0 py-1">Score {r.score}/{r.max_score} — correct {r.correct}, wrong {r.wrong}, blank {r.blank}, multi {r.multiple} <span className="text-slate-400">({new Date(r.created_at).toLocaleString()})</span></div>))}{!results.length && <div className="text-slate-500">No results yet.</div>}</div>
        </div>
      </div>
      <div className="bg-white border border-slate-200 rounded p-4 space-y-4">
        <div>
          <div className="font-medium text-sm mb-2">Analytics</div>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3 text-sm">
            <div className="border rounded p-2"><div className="text-xs text-slate-500">Evaluated pages</div><div className="text-lg font-semibold">{analytics?.evaluated_pages ?? 0}</div></div>
            <div className="border rounded p-2"><div className="text-xs text-slate-500">Average</div><div className="text-lg font-semibold">{analytics?.average_percentage ?? 0}%</div></div>
            <div className="border rounded p-2"><div className="text-xs text-slate-500">Highest</div><div className="text-lg font-semibold">{analytics?.highest_percentage ?? 0}%</div></div>
            <div className="border rounded p-2"><div className="text-xs text-slate-500">Lowest</div><div className="text-lg font-semibold">{analytics?.lowest_percentage ?? 0}%</div></div>
            <div className="border rounded p-2"><div className="text-xs text-slate-500">Passed</div><div className="text-lg font-semibold">{analytics?.pass_count ?? 0}/{analytics?.evaluated_pages ?? 0}</div></div>
          </div>
        </div>
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
          <div>
            <div className="text-xs font-medium mb-2">Grade distribution</div>
            <div className="space-y-1 text-xs">{Object.entries(analytics?.grade_bands || {}).map(([band, count])=>(<div key={band} className="flex items-center gap-2"><span className="w-20 text-slate-500">{band.replace("_", " ")}</span><div className="flex-1 bg-slate-100 rounded h-3"><div className="bg-brand-700 h-3 rounded" style={{ width: `${analytics?.evaluated_pages ? Math.round((Number(count)/analytics.evaluated_pages)*100) : 0}%` }} /></div><span className="w-8 text-right">{String(count)}</span></div>))}{!analytics?.grade_bands && <div className="text-slate-500">No data.</div>}</div>
          </div>
          <div className="max-h-64 overflow-auto">
            <table className="min-w-full text-xs"><thead className="bg-slate-50"><tr><th className="text-left px-2 py-1 border-b">Q</th><th className="text-left px-2 py-1 border-b">Key</th><th className="text-left px-2 py-1 border-b">Accuracy</th><th className="text-left px-2 py-1 border-b">Confidence</th><th className="text-left px-2 py-1 border-b">Flags</th></tr></thead>
              <tbody>{(analytics?.questions || []).map((q:any)=>(<tr key={q.question_number} className="border-b last:border-0"><td className="px-2 py-1">{q.question_number}</td><td className="px-2 py-1">{q.correct_option}</td><td className="px-2 py-1">{q.accuracy}%</td><td className="px-2 py-1">{Math.round(q.average_confidence*100)}%</td><td className="px-2 py-1">{q.needs_review ? <span className="text-amber-700">review</span> : "-"}</td></tr>))}{!(analytics?.questions || []).length && <tr><td className="px-2 py-3 text-slate-500" colSpan={5}>No question stats.</td></tr>}</tbody>
            </table>
          </div>
        </div>
        <div className="text-xs text-slate-600 border-t pt-3">
          <div className="font-medium mb-1">Calibration hints</div>
          {(calibration?.suggestions || []).length ? <ul className="list-disc pl-5 space-y-1">{calibration.suggestions.map((s:string, i:number)=><li key={i}>{s}</li>)}</ul> : <div>No calibration warnings. Pages: {calibration?.pages_scanned ?? 0}, needing review: {calibration?.pages_needing_review ?? 0}, without sheet code: {calibration?.pages_without_sheet_code ?? 0}.</div>}
        </div>
      </div>
    </div>
  );
}
