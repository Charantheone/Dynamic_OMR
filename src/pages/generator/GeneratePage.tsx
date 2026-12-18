import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { Exam, OmrTemplate, TemplateVersion } from "@/types/app";

export function GeneratePage() {
  const [exams, setExams] = useState<Exam[]>([]);
  const [examId, setExamId] = useState("");
  const [templates, setTemplates] = useState<OmrTemplate[]>([]);
  const [templateId, setTemplateId] = useState("");
  const [versions, setVersions] = useState<TemplateVersion[]>([]);
  const [versionId, setVersionId] = useState("");
  const [sheets, setSheets] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const loadExams = async () => { const ex = await api.listExams(); setExams(ex); if (!examId && ex[0]) setExamId(ex[0].id); };
  const loadTemplates = async (eid: string) => { const t = await api.listTemplates(eid); setTemplates(t); setTemplateId(t[0]?.id || ""); };
  const loadVersions = async (tid: string) => { if (!tid) { setVersions([]); setVersionId(""); return; } const v = await api.listTemplateVersions(tid); setVersions(v); const locked = v.find(x => x.is_locked) || v[0]; setVersionId(locked?.id || ""); };
  const loadSheets = async (eid: string) => { if (!eid) return setSheets([]); setSheets(await api.listGeneratedSheets(eid)); };

  useEffect(() => { loadExams().catch((e:any)=>setError(e.message)); }, []);
  useEffect(() => { if (examId) { loadTemplates(examId).catch((e:any)=>setError(e.message)); loadSheets(examId).catch((e:any)=>setError(e.message)); } }, [examId]);
  useEffect(() => { loadVersions(templateId).catch((e:any)=>setError(e.message)); }, [templateId]);

  const generate = async () => {
    setError(""); setMsg(""); setBusy(true);
    try {
      const r = await api.generateSheets({ exam_id: examId, template_version_id: versionId });
      setMsg(`Generated ${r.count} sheet(s). Files saved under exam Generated folder.`);
      await loadSheets(examId);
    } catch (e:any) { setError(e.message); } finally { setBusy(false); }
  };

  const calibration = async () => {
    setError(""); setMsg(""); setBusy(true);
    try {
      const r = await api.generateCalibration({ exam_id: examId, template_version_id: versionId });
      setMsg(`Calibration sheet created: ${r.pdf_path}`);
      const saved = await api.saveCalibrationPdf(r.pdf_path);
      if (saved?.path) setMsg(`Calibration sheet saved to: ${saved.path}`);
    } catch (e:any) { setError(e.message); } finally { setBusy(false); }
  };

  const saveSheet = async (id: string) => {
    setError(""); try { const r = await api.saveGeneratedSheet(id); if (r?.path) setMsg(`Saved PDF: ${r.path}`); } catch(e:any){ setError(e.message); }
  };

  const selectedVersion = versions.find(v => v.id === versionId);

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">Generate OMR</h1><p className="text-slate-600 text-sm">Generate A4 OMR PDFs from a locked template version using registration marks.</p></div>

      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}

      <div className="bg-white border border-slate-200 rounded p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
        <label className="text-sm block"><span>Exam</span><select className="mt-1 w-full border rounded px-3 py-2" value={examId} onChange={e=>setExamId(e.target.value)}>{exams.map(x=><option key={x.id} value={x.id}>{x.code} - {x.name}</option>)}</select></label>
        <label className="text-sm block"><span>Template</span><select className="mt-1 w-full border rounded px-3 py-2" value={templateId} onChange={e=>setTemplateId(e.target.value)}><option value="">Select template...</option>{templates.map(t=><option key={t.id} value={t.id}>{t.name}</option>)}</select></label>
        <label className="text-sm block"><span>Template Version (locked required)</span><select className="mt-1 w-full border rounded px-3 py-2" value={versionId} onChange={e=>setVersionId(e.target.value)}><option value="">Select version...</option>{versions.map(v=><option key={v.id} value={v.id}>v{v.version_number} - {v.status}{v.is_locked?" (locked)":""} - {v.total_questions}Q/{v.options_per_question}opt/{v.columns_count}col</option>)}</select></label>
        <div className="md:col-span-3 flex gap-2 flex-wrap">
          <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy || !examId || !versionId || !selectedVersion?.is_locked} onClick={generate}>{busy ? "Working..." : "Generate Sheets for Registered Students"}</button>
          <button className="border rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy || !examId || !versionId} onClick={calibration}>Generate Calibration Sheet</button>
        </div>
        <div className="md:col-span-3 text-xs text-slate-500">Uses registered students for the selected exam. Template version must be published/locked. Templates with 50 questions or fewer are printed two students per A4 sheet; upload the printed page as one scan and both halves are evaluated separately. PDFs are stored in `%LOCALAPPDATA%\OMREvaluation\Exams\&lt;ExamCode&gt;\Generated`.</div>

      </div>

      <div className="bg-white border border-slate-200 rounded overflow-auto">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50 text-slate-600"><tr>{["Created","Sheet Code","Student ID","Layout","Status","PDF Path","Action"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>

          <tbody>
            {sheets.map(s => (
              <tr key={s.id} className="border-b last:border-0">
                <td className="px-3 py-2 whitespace-nowrap">{new Date(s.created_at).toLocaleString()}</td>
                <td className="px-3 py-2 font-mono text-xs">{s.sheet_code.slice(0,12)}...</td>
                <td className="px-3 py-2 font-mono text-xs">{s.student_id.slice(0,8)}...</td>
                <td className="px-3 py-2 text-xs">{s.sheets_per_page === 2 ? `2-up slot ${s.sheet_slot}` : "Full page"}</td>
                <td className="px-3 py-2">{s.status}</td>
                <td className="px-3 py-2 text-xs text-slate-600 max-w-[360px] truncate" title={s.pdf_path}>{s.pdf_path}</td>
                <td className="px-3 py-2"><button className="text-blue-700" onClick={()=>saveSheet(s.id)}>Save PDF</button></td>
              </tr>

            ))}
            {!sheets.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={7}>No generated sheets yet.</td></tr>}

          </tbody>
        </table>
      </div>
    </div>
  );
}
