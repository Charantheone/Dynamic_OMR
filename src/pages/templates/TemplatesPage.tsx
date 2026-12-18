import { useEffect, useMemo, useState } from "react";
import { api } from "@/services/api";
import type { Exam, OmrTemplate, TemplateVersion } from "@/types/app";

export function TemplatesPage() {
  const [exams, setExams] = useState<Exam[]>([]); const [examId, setExamId] = useState("");
  const [templates, setTemplates] = useState<OmrTemplate[]>([]); const [selectedId, setSelectedId] = useState("");
  const [versions, setVersions] = useState<TemplateVersion[]>([]); const [name, setName] = useState("A4 OMR Template");
  const [form, setForm] = useState({ total_questions: 100, options_per_question: 4, columns_count: 4, bubble_radius_mm: 2.5, layout_mode: "compact", questions_per_page: 100 });
  const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [validation, setValidation] = useState<any>(null); const [previewPage, setPreviewPage] = useState(1);

  const selected = templates.find(t => t.id === selectedId) || null;
  const latest = versions[0] || null;
  const loadExams = async () => { const ex = await api.listExams(); setExams(ex); if(!examId && ex[0]) setExamId(ex[0].id); };
  const loadTemplates = async (eid: string) => { if(!eid) return; const t = await api.listTemplates(eid); setTemplates(t); if(t[0]) setSelectedId(t[0].id); else { setSelectedId(""); setVersions([]);} };
  const loadVersions = async (tid: string) => { if(!tid) return; setVersions(await api.listTemplateVersions(tid)); };
  useEffect(() => { loadExams().catch((e:any)=>setError(e.message)); }, []);
  useEffect(() => { if(examId) loadTemplates(examId).catch((e:any)=>setError(e.message)); }, [examId]);
  useEffect(() => { if(selectedId) loadVersions(selectedId).catch((e:any)=>setError(e.message)); }, [selectedId]);

  const payload = () => ({ ...form, page_size: "A4", orientation: "portrait", layout_json: { layout_mode: form.layout_mode, questions_per_page: form.layout_mode === "reference" ? 50 : form.questions_per_page } });
  const validate = async () => {
    setError(""); setMsg("");
    try {
      const r = await api.validateTemplateLayout(payload());
      setValidation(r); setPreviewPage(1);
      const m = r.metrics || {}; setMsg(r.ok ? `Layout OK (${m.pages} page(s), ${m.rows_per_col} rows/col, row ${m.available_row_pitch_mm}/${m.min_row_pitch_mm}mm, right clearance ${m.right_edge_clearance_mm}mm).` : "Layout invalid");
    } catch(e:any){
      let detail: any = null;
      try { detail = JSON.parse(e.message); } catch { /* ignore */ }
      setValidation(detail || null);
      const m = detail?.message || detail?.detail?.message || e.message;
      const metrics = detail?.metrics || detail?.detail?.metrics;
      const sugg = detail?.suggestions || detail?.detail?.suggestions || [];
      const extra = metrics ? `\nRows/col=${metrics.rows_per_col}, required row pitch=${metrics.min_row_pitch_mm}mm, available=${metrics.available_row_pitch_mm}mm, required option width=${metrics.required_option_width_mm}mm, available col width=${metrics.available_col_width_mm}mm.` : "";
      const sugText = sugg.length ? `\nSuggestions: ${sugg.map((s:any)=>s.message).join(" ")}` : "";
      setError((typeof m === "string" ? m : JSON.stringify(m)) + extra + sugText);
    }
  };
  const createTemplate = async () => { setError(""); setMsg(""); try { const tpl = await api.createTemplate({ exam_id: examId, name, description: "", version: payload() }); setMsg("Template created (v1 draft)."); await loadTemplates(examId); setSelectedId(tpl.id); } catch (e:any) { setError(e.message); setValidation(e?.data || null); } };
  const addVersion = async () => { if(!selectedId) return; setError(""); setMsg(""); try { await api.createTemplateVersion(selectedId, payload()); setMsg("New version created."); await loadVersions(selectedId); } catch(e:any){ setError(e.message); setValidation(e?.data || null); } };
  const publishLatest = async () => { if(!latest) return; setError(""); setMsg(""); try { await api.publishTemplateVersion(latest.id); setMsg(`Version v${latest.version_number} published/locked.`); await loadVersions(selectedId); } catch(e:any){ setError(e.message); } };

  const preview = useMemo(() => {
    const q = latest?.total_questions ?? form.total_questions;
    const opts = latest?.options_per_question ?? form.options_per_question;
    const cols = latest?.columns_count ?? form.columns_count;
    const perCol = Math.ceil(q / cols);
    let storedLayout: any = null;
    try { storedLayout = latest?.layout_json ? JSON.parse(latest.layout_json) : null; } catch { storedLayout = null; }
    const layout = validation?.layout || storedLayout;
    const cfg = layout?.config;
    const metrics = layout?.metrics || validation?.metrics;
    return {
      q, opts, cols, perCol,
      positions: layout?.positions || [],
      pageWidth: layout?.page?.width_mm || 210,
      pageHeight: layout?.page?.height_mm || 297,
      margins: layout?.margins_mm || { margin_left_mm: 12, margin_right_mm: 12, margin_top_mm: 10, margin_bottom_mm: 10 },
      regions: layout?.regions_mm || {},
      colGap: cfg?.column_gap_mm ?? 6,
      bubbleRadius: cfg?.bubble_radius_mm ?? form.bubble_radius_mm,
      rightSafe: layout?.column_right_safe_mm ?? cfg?.column_right_safe_mm ?? 2.175,
      rightClearance: metrics?.right_edge_clearance_mm,
      hasExact: Array.isArray(layout?.positions) && layout.positions.length > 0,
      reference: layout?.reference || null,
      pages: layout?.pages || [],
      zones: layout?.zones_mm || {},
      registrationMarks: layout?.registration_marks || [],
      labelsInside: Boolean(layout?.option_labels_inside_bubbles),
      printQr: Boolean(layout?.print_qr),
      collisions: layout?.collisions || [],
    };
  }, [latest, form, validation]);

  const pageCount = Math.max(1, preview.pages.length || 1);
  const safePreviewPage = Math.min(Math.max(1, previewPage), pageCount);
  const pagePositions = preview.positions.filter((p:any) => Number(p.page || 1) === safePreviewPage);
  const mmScale = 280 / 210;

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">OMR Templates</h1><p className="text-slate-600 text-sm">Versioned A4 template config with geometry-based layout validation.</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2 whitespace-pre-wrap">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}

      <div className="bg-white border border-slate-200 rounded p-4 grid grid-cols-1 md:grid-cols-4 gap-3">
        <label className="text-sm block md:col-span-2"><span>Exam</span><select className="mt-1 w-full border rounded px-3 py-2" value={examId} onChange={e=>setExamId(e.target.value)}>{exams.map(x=><option key={x.id} value={x.id}>{x.code} - {x.name}</option>)}</select></label>
        <label className="text-sm block md:col-span-2"><span>Template Name</span><input className="mt-1 w-full border rounded px-3 py-2" value={name} onChange={e=>setName(e.target.value)} /></label>
        <Num label="Total Questions" value={form.total_questions} onChange={v=>setForm({...form,total_questions:v, questions_per_page: form.layout_mode === "reference" ? 50 : v})} />
        <Num label="Options / Question" value={form.options_per_question} onChange={v=>setForm({...form,options_per_question:v})} />
        <label className="text-sm block"><span>Columns</span><select className="mt-1 w-full border rounded px-3 py-2" value={form.columns_count} onChange={e=>setForm({...form,columns_count:Number(e.target.value)})}><option value={1}>1</option><option value={2}>2</option><option value={3}>3</option><option value={4}>4</option></select></label>
        <Num label="Bubble Radius (mm)" step="0.001" value={form.bubble_radius_mm} onChangeFloat={v=>setForm({...form,bubble_radius_mm:v})} />
        <label className="text-sm block"><span>Layout mode</span><select className="mt-1 w-full border rounded px-3 py-2" value={form.layout_mode} onChange={e=>{
          const mode = e.target.value;
          setForm({...form, layout_mode: mode, ...(mode === "reference" ? {columns_count:4, options_per_question:4, bubble_radius_mm:2.7165, questions_per_page:50} : {})});
        }}><option value="standard">Standard</option><option value="compact">Compact</option><option value="ultra_compact">Ultra-compact (single A4, dense)</option><option value="multi_page">Multi-page</option><option value="reference">Reference (sample/50.JPG geometry)</option></select></label>
        <Num label="Questions / page (multi-page)" value={form.questions_per_page} onChange={v=>setForm({...form,questions_per_page:v})} />
        <div className="md:col-span-4 flex gap-2 flex-wrap">
          <button className="border rounded px-4 py-2 text-sm" onClick={validate}>Validate Layout</button>
          <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm" onClick={createTemplate}>Create Template (v1)</button>
          <button className="border rounded px-4 py-2 text-sm disabled:opacity-50" disabled={!selectedId} onClick={addVersion}>Add Version</button>
          <button className="border rounded px-4 py-2 text-sm disabled:opacity-50" disabled={!latest || latest.is_locked} onClick={publishLatest}>Publish/Lock Latest</button>
        </div>
        {validation?.metrics && <div className="md:col-span-4 text-xs bg-slate-50 border rounded p-2 space-y-1">
          <div><b>Metrics:</b> pages {validation.metrics.pages}, questions/page {validation.metrics.questions_per_page}, rows/col {validation.metrics.rows_per_col}</div>
          <div>Row pitch: required {validation.metrics.min_row_pitch_mm}mm / available {validation.metrics.available_row_pitch_mm}mm. Option width: required {validation.metrics.required_option_width_mm}mm / available col {validation.metrics.available_col_width_mm}mm.</div>
          {(validation.suggestions||[]).length>0 && <div className="text-amber-700">Suggestions: {(validation.suggestions||[]).map((s:any)=>s.message).join(" ")}</div>}
        </div>}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded overflow-auto">
          <div className="px-3 py-2 border-b font-medium text-sm">Templates / Versions</div>
          <div className="p-3 border-b text-sm">
            <label className="block"><span className="text-slate-600">Selected template</span>
              <select className="mt-1 w-full border rounded px-2 py-1.5" value={selectedId} onChange={e=>setSelectedId(e.target.value)}>
                {templates.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
              </select>
            </label>
          </div>
          <table className="min-w-full text-sm"><thead className="bg-slate-50"><tr>{["Ver","Status","Q","Opts","Cols","Radius","Locked"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
            <tbody>{versions.map(v=>(<tr key={v.id} className="border-b last:border-0"><td className="px-3 py-2">v{v.version_number}</td><td className="px-3 py-2">{v.status}</td><td className="px-3 py-2">{v.total_questions}</td><td className="px-3 py-2">{v.options_per_question}</td><td className="px-3 py-2">{v.columns_count}</td><td className="px-3 py-2">{v.bubble_radius_mm}</td><td className="px-3 py-2">{v.is_locked ? "Yes" : "No"}</td></tr>))}{!versions.length && <tr><td className="px-3 py-4 text-slate-500" colSpan={7}>No versions.</td></tr>}</tbody></table>
        </div>

        <div className="bg-white border border-slate-200 rounded p-4">
          <div className="font-medium text-sm mb-2">A4 Layout Preview {preview.hasExact ? "(geometry-accurate)" : "(schematic)"}</div>
          <div className="text-xs text-slate-500 mb-2">
            Questions: {preview.q}, Options: {preview.opts}, Columns: {preview.cols}, Rows/col: {preview.perCol}.
            {pageCount > 1 && <> Page <select className="border rounded px-1 py-0.5 mx-1" value={safePreviewPage} onChange={e=>setPreviewPage(Number(e.target.value))}>{Array.from({length:pageCount},(_,i)=><option key={i+1} value={i+1}>{i+1}</option>)}</select> of {pageCount}.</>}
            {preview.rightClearance !== undefined ? <> Right-edge bubble clearance: <b>{preview.rightClearance} mm</b> (minimum 2.0 mm + line half-width).</> : <> Click <b>Validate Layout</b> to load exact stored geometry.</>}
          </div>
          {preview.rightClearance !== undefined && preview.rightClearance < 2.0 && <div className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded p-2 mb-2">Warning: right-edge bubble clearance is below the 2 mm safety gap.</div>}
          {preview.collisions.length > 0 && <div className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded p-2 mb-2">Collisions: {JSON.stringify(preview.collisions)}</div>}
          <div className="border border-slate-400 rounded bg-white mx-auto relative overflow-hidden" style={{width: "280px", height: "396px"}}>
            {preview.hasExact ? (
              <>
                {Object.entries(preview.zones).map(([key, z]:any) => <div key={key} className="absolute border border-slate-300" style={{left:z.left*mmScale, top:(preview.pageHeight-z.top)*mmScale, width:(z.right-z.left)*mmScale, height:(z.top-z.bottom)*mmScale}} />)}
                {preview.registrationMarks.map((m:any, i:number) => <div key={i} className="absolute bg-black" style={{left:m.x_mm*mmScale, top:(preview.pageHeight-m.y_mm-m.size_mm)*mmScale, width:m.size_mm*mmScale, height:m.size_mm*mmScale}} />)}
                <div className="absolute text-center font-semibold" style={{left:0, right:0, top:(preview.pageHeight-preview.zones.header?.top+7)*mmScale, fontSize:"8px"}}>HEADER / EXAM INFO</div>
                <div className="absolute left-1/2 -translate-x-1/2 text-slate-500" style={{top:(preview.pageHeight-preview.zones.student_info?.top+8)*mmScale, fontSize:"6px"}}>Student details (no QR)</div>
                <div className="absolute left-1/2 -translate-x-1/2 text-slate-500" style={{top:(preview.pageHeight-preview.zones.instructions?.top+5)*mmScale, fontSize:"6px"}}>Instructions</div>
                {preview.reference?.panels_mm?.map((panel:any) => (
                  <div key={panel.column} className="absolute border border-slate-600" style={{left:panel.left*mmScale, top:(preview.pageHeight-panel.top)*mmScale, width:(panel.right-panel.left)*mmScale, height:(panel.top-panel.bottom)*mmScale}}>
                    <div className="absolute border-l border-slate-600" style={{left:(panel.question_number_right-panel.left)*mmScale, top:0, bottom:0}} />
                  </div>
                ))}
                {pagePositions.map((p:any, i:number) => {
                  const r = Number(p.r_mm);
                  const x = Number(p.x_mm);
                  const y = Number(p.y_mm);
                  const size = r * 2 * mmScale;
                  return (
                    <div key={i}>
                      <div className="absolute rounded-full border border-slate-700 flex items-center justify-center" title={`${p.question}${p.option_label} @ ${x}mm, ${y}mm`} style={{left:(x-r)*mmScale, top:(preview.pageHeight-y-r)*mmScale, width:size, height:size, fontSize:"5px", lineHeight:1}}>{preview.labelsInside ? p.option_label : ""}</div>
                      <div className="absolute text-slate-700" style={{left:(p.question_label_x_mm ?? (x-r-1.2))*mmScale, top:(preview.pageHeight-y-1)*mmScale, fontSize:"5px", transform:p.question_label_x_mm?"translateX(-50%)":"translateX(-100%)"}}>{p.question}</div>
                    </div>
                  );
                })}
                <div className="absolute text-[5px] text-slate-500" style={{left:preview.margins.margin_left_mm*mmScale, top:(preview.pageHeight-preview.zones.footer?.bottom+6)*mmScale}}>Sheet ID (no QR)</div>
                <div className="absolute right-0 text-[5px] text-slate-500" style={{top:(preview.pageHeight-preview.zones.footer?.bottom+6)*mmScale}}>Do not fold or damage registration marks</div>
              </>
            ) : (
              <>
                <div className="border border-black/60 h-5 mb-1 flex items-center justify-center text-[8px]">HEADER / EXAM INFO</div>
                <div className="border border-black/40 h-8 mb-1 text-[7px] p-1">Student details (no QR)</div>
                <div className="border border-black/30 h-4 mb-1 text-[7px] px-1">Instructions</div>
                <div className="relative">
                  {Array.from({length: Math.max(0, preview.cols - 1)}).map((_, idx) => (
                    <div key={idx} className="absolute border-l border-dashed border-slate-400" style={{ left: `${((idx + 1) / preview.cols) * 100}%`, top: 0, bottom: 0 }} />
                  ))}
                  <div className="grid gap-1" style={{gridTemplateColumns: `repeat(${preview.cols}, minmax(0,1fr))`}}>
                    {Array.from({length: preview.cols}).map((_, c) => (
                      <div key={c} className="p-1 min-h-[220px] border-r-2 border-slate-700">
                        {Array.from({length: Math.min(12, preview.perCol)}).map((__, r) => {
                          const q = c * preview.perCol + r + 1;
                          const rowPositions = preview.positions.filter((p:any) => Number(p.question) === q && Number(p.page) === 1);
                          return (
                            <div key={r} className="flex items-center gap-0.5 mb-0.5">
                              <span className="w-3 text-[6px] text-slate-600">{q}</span>
                              {rowPositions.length
                                ? rowPositions.map((p:any, oi:number) => <span key={oi} title={`${p.option_label} @ ${p.x_mm}mm`} className="inline-block rounded-full border border-slate-600" style={{ width: `${Math.max(4, preview.bubbleRadius * 1.1)}px`, height: `${Math.max(4, preview.bubbleRadius * 1.1)}px` }} />)
                                : Array.from({length: Math.min(preview.opts, 6)}).map((___, o) => <span key={o} className="inline-block w-2 h-2 rounded-full border border-slate-500" />)}
                            </div>
                          );
                        })}
                        {preview.perCol > 12 && <div className="text-[7px] text-slate-400">... {preview.perCol - 12} more rows</div>}
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function Num({label, value, onChange, onChangeFloat, step}:{label:string; value:number; onChange?: (v:number)=>void; onChangeFloat?: (v:number)=>void; step?: string}) {
  return <label className="text-sm block"><span>{label}</span><input type="number" step={step||"1"} className="mt-1 w-full border rounded px-3 py-2" value={value} onChange={e=>{ const n = step ? Number(e.target.value) : parseInt(e.target.value||"0",10); step ? onChangeFloat?.(n) : onChange?.(n); }} /></label>;
}
