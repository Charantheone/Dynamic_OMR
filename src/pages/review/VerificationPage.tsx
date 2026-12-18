import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { Exam } from "@/types/app";

export function VerificationPage() {
  const [exams, setExams] = useState<Exam[]>([]); const [examId, setExamId] = useState(""); const [batches, setBatches] = useState<any[]>([]);
  const [batchId, setBatchId] = useState(""); const [pages, setPages] = useState<any[]>([]); const [pageId, setPageId] = useState("");
  const [responses, setResponses] = useState<any[]>([]); const [image, setImage] = useState<any>(null); const [variant, setVariant] = useState<"processed"|"original">("processed");
  const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false); const [onlyFlagged, setOnlyFlagged] = useState(true);

  useEffect(()=>{ api.listExams().then(ex=>{ setExams(ex); if(ex[0]) setExamId(ex[0].id); }).catch((e:any)=>setError(e.message)); },[]);
  useEffect(()=>{ if(!examId) return; api.listScanBatches(examId).then(b=>{ setBatches(b); setBatchId(b[0]?.id||""); }).catch((e:any)=>setError(e.message)); },[examId]);
  useEffect(()=>{ if(!batchId) { setPages([]); setPageId(""); return; } api.listScanPages(batchId).then(p=>{ setPages(p); const flagged=p.find((x:any)=>x.status==="needs_review")||p[0]; setPageId(flagged?.id||""); }).catch((e:any)=>setError(e.message)); },[batchId]);
  useEffect(()=>{ if(!pageId) { setResponses([]); setImage(null); return; } Promise.all([api.getScanPageResponses(pageId), api.getScanPageImage(pageId, variant).catch(()=>null)]).then(([r,img])=>{ setResponses(r); setImage(img); }).catch((e:any)=>setError(e.message)); },[pageId, variant]);

  const patch = async (id:string, payload:any) => { setBusy(true); setError(""); setMsg(""); try { const r=await api.patchScanResponse(id,payload); setResponses(await api.getScanPageResponses(pageId)); setMsg(r.rescore?`Saved and rescored (${r.rescore.score}/${r.rescore.max_score}).`:"Saved."); } catch(e:any){ setError(e.message); } finally { setBusy(false); } };
  const shown = responses.filter(r => !onlyFlagged || r.is_multiple || r.is_blank || (r.confidence ?? 0) < 0.35);
  const page = pages.find(p=>p.id===pageId);

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">Manual Verification</h1><p className="text-slate-600 text-sm">Review uncertain detections and correct responses (auto-rescores when a score exists).</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}
      <div className="bg-white border border-slate-200 rounded p-4 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <label className="text-sm block"><span>Exam</span><select className="mt-1 w-full border rounded px-3 py-2" value={examId} onChange={e=>setExamId(e.target.value)}>{exams.map(x=><option key={x.id} value={x.id}>{x.code}</option>)}</select></label>
        <label className="text-sm block"><span>Batch</span><select className="mt-1 w-full border rounded px-3 py-2" value={batchId} onChange={e=>setBatchId(e.target.value)}>{batches.map(b=><option key={b.id} value={b.id}>{b.name}</option>)}</select></label>
        <label className="text-sm block"><span>Page</span><select className="mt-1 w-full border rounded px-3 py-2" value={pageId} onChange={e=>setPageId(e.target.value)}>{pages.map(p=><option key={p.id} value={p.id}>#{p.page_number} {p.status}</option>)}</select></label>
        <label className="text-sm flex items-center gap-2 pb-2"><input type="checkbox" checked={onlyFlagged} onChange={e=>setOnlyFlagged(e.target.checked)} />Show flagged only</label>
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded p-4">
          <div className="flex items-center justify-between mb-2"><div className="font-medium text-sm">Page image {page?.sheet_code_detected ? <span className="text-slate-500 font-normal">(sheet {page.sheet_code_detected})</span>:null}</div><select className="border rounded px-2 py-1 text-xs" value={variant} onChange={e=>setVariant(e.target.value as any)}><option value="processed">Processed</option><option value="original">Original</option></select></div>
          <div className="bg-slate-50 rounded p-2 min-h-[240px] flex justify-center">{image ? <img className="max-h-[520px] object-contain" src={`data:${image.mime};base64,${image.content_base64}`} alt="scan"/> : <span className="text-sm text-slate-500 self-center">No image.</span>}</div>
        </div>
        <div className="bg-white border border-slate-200 rounded p-4">
          <div className="font-medium text-sm mb-2">Responses ({shown.length}/{responses.length})</div>
          <div className="max-h-[560px] overflow-auto space-y-1 text-xs">
            {shown.map(r=>(<div key={r.id} className={`border rounded px-2 py-1 flex items-center gap-2 ${r.is_multiple||r.is_blank||(r.confidence??0)<0.35?"border-amber-300 bg-amber-50":""}`}>
              <span className="w-10">Q{r.question_number}</span>
              <select className="border rounded px-1 py-0.5" value={r.is_blank?"BLANK":r.is_multiple?"MULTI":(r.selected_option||"?")} disabled={busy} onChange={e=>{const v=e.target.value; if(v==="BLANK") patch(r.id,{is_blank:true,is_multiple:false}); else if(v==="MULTI") patch(r.id,{is_multiple:true,is_blank:false}); else patch(r.id,{selected_option:v,is_blank:false,is_multiple:false});}}>
                <option value="?">?</option>{["A","B","C","D","E"].map(x=><option key={x} value={x}>{x}</option>)}<option value="MULTI">MULTI</option><option value="BLANK">BLANK</option>
              </select>
              <span className="text-slate-500">{Math.round((r.confidence||0)*100)}%</span>
              {r.is_multiple && <span className="text-amber-700">multiple</span>}{r.is_blank && <span className="text-slate-500">blank</span>}
            </div>))}
            {!shown.length && <div className="text-slate-500">No responses to show.</div>}
          </div>
        </div>
      </div>
    </div>
  );
}
