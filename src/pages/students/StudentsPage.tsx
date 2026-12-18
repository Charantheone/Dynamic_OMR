import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { Exam, Student } from "@/types/app";

const empty: Partial<Student> = { registration_number: "", hall_ticket_number: "", name: "", class_name: "", group_name: "", institution_name: "", mobile_number: "", email: "", is_active: true };

export function StudentsPage() {
  const [items, setItems] = useState<Student[]>([]);
  const [form, setForm] = useState<Partial<Student>>(empty);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [importErrors, setImportErrors] = useState<any[]>([]);
  const [exams, setExams] = useState<Exam[]>([]);
  const [selectedExamId, setSelectedExamId] = useState("");
  const [regs, setRegs] = useState<any[]>([]);
  const [studentId, setStudentId] = useState("");

  const load = async () => { try { setItems(await api.listStudents(q)); } catch (e: any) { setError(e.message); } };
  const loadRegs = async (examId: string) => { if (!examId) { setRegs([]); return; } try { setRegs(await api.listExamRegistrations(examId)); } catch (e: any) { setError(e.message); } };
  useEffect(() => { load(); api.listExams().then((ex)=>{ setExams(ex); if (ex[0]) setSelectedExamId(ex[0].id); }).catch(()=>{}); }, []);
  useEffect(() => { if (selectedExamId) loadRegs(selectedExamId); }, [selectedExamId]);

  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setError(""); setMsg("");
    try {
      if (editingId) await api.updateStudent(editingId, form); else await api.createStudent(form);
      setForm(empty); setEditingId(null); await load(); setMsg("Saved.");
    } catch (e: any) { setError(e.message); }
  };
  const edit = (x: Student) => { setEditingId(x.id); setForm({ ...x }); };
  const del = async (id: string) => { if (!confirm("Delete student?")) return; try { await api.deleteStudent(id); await load(); } catch (e: any) { setError(e.message); } };
  const importXlsx = async (dryRun: boolean) => {
    setError(""); setMsg(""); setImportErrors([]);
    try {
      const r = await api.importStudents(dryRun);
      if (r) { setMsg(`${dryRun ? "Preview" : "Import"}: ${r.imported}/${r.total_rows} imported, valid ${r.valid}, invalid ${r.invalid}, duplicates ${r.duplicates}.`); setImportErrors(r.errors || []); if(!dryRun) await load(); }
    } catch (e: any) { setError(e.message); }
  };
  const exportXlsx = async () => {
    setError(""); setMsg("");
    try { const r = await api.exportStudents(); if (r?.path) setMsg(`Exported: ${r.path}`); } catch (e: any) { setError(e.message); }
  };
  const register = async () => {
    if (!selectedExamId || !studentId) return;
    setError(""); setMsg("");
    try { const r = await api.registerStudent(selectedExamId, studentId); setMsg(r.already_registered ? "Student already registered." : "Student registered."); await loadRegs(selectedExamId); }
    catch (e: any) { setError(e.message); }
  };

  return (
    <div className="space-y-4">
      <div className="flex items-end justify-between gap-4"><div><h1 className="text-2xl font-semibold">Students</h1><p className="text-slate-600 text-sm">Manage students, Excel import/export, and exam registration.</p></div>
        <div className="flex gap-2 flex-wrap"><input className="border rounded px-3 py-2 text-sm" placeholder="Search..." value={q} onChange={e=>setQ(e.target.value)} /><button className="border rounded px-3 py-2 text-sm" onClick={load}>Search</button><button className="border rounded px-3 py-2 text-sm" onClick={()=>importXlsx(true)}>Preview Import</button><button className="border rounded px-3 py-2 text-sm" onClick={()=>importXlsx(false)}>Import XLSX</button><button className="border rounded px-3 py-2 text-sm" onClick={exportXlsx}>Export XLSX</button></div>
      </div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}
      {importErrors.length > 0 && <div className="bg-amber-50 border border-amber-200 rounded p-3"><div className="text-sm font-medium text-amber-900 mb-2">Import issues (first {Math.min(importErrors.length, 20)})</div><div className="max-h-40 overflow-auto text-xs text-amber-900 space-y-1">{importErrors.slice(0,20).map((e,i)=><div key={i}>Row {e.row}: {e.message}</div>)}</div></div>}
      <form onSubmit={save} className="bg-white border border-slate-200 rounded p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
        <Input label="Registration No." value={form.registration_number || ""} onChange={v => setForm({ ...form, registration_number: v })} required />
        <Input label="Hall Ticket No." value={form.hall_ticket_number || ""} onChange={v => setForm({ ...form, hall_ticket_number: v })} required />
        <Input label="Name" value={form.name || ""} onChange={v => setForm({ ...form, name: v })} required />
        <Input label="Class" value={form.class_name || ""} onChange={v => setForm({ ...form, class_name: v })} />
        <Input label="Group" value={form.group_name || ""} onChange={v => setForm({ ...form, group_name: v })} />
        <Input label="Institution" value={form.institution_name || ""} onChange={v => setForm({ ...form, institution_name: v })} />
        <div className="md:col-span-3 flex gap-2">
          <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm">{editingId ? "Update Student" : "Add Student"}</button>
          {editingId && <button type="button" className="border rounded px-4 py-2 text-sm" onClick={() => { setEditingId(null); setForm(empty); }}>Cancel</button>}
        </div>
      </form>
      <div className="bg-white border border-slate-200 rounded overflow-auto">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50 text-slate-600"><tr>{["Reg No","Hall Ticket","Name","Class","Group","Institution","Actions"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
          <tbody>
            {items.map(x => (
              <tr key={x.id} className="border-b last:border-0">
                <td className="px-3 py-2">{x.registration_number}</td><td className="px-3 py-2">{x.hall_ticket_number}</td><td className="px-3 py-2">{x.name}</td>
                <td className="px-3 py-2">{x.class_name}</td><td className="px-3 py-2">{x.group_name}</td><td className="px-3 py-2">{x.institution_name}</td>
                <td className="px-3 py-2 space-x-2"><button className="text-blue-700" onClick={()=>edit(x)}>Edit</button><button className="text-red-700" onClick={()=>del(x.id)}>Delete</button></td>
              </tr>
            ))}
            {!items.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={7}>No students found.</td></tr>}
          </tbody>
        </table>
      </div>

      <div className="bg-white border border-slate-200 rounded p-4 space-y-3">
        <h2 className="font-semibold">Exam Student Registration</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <label className="text-sm block"><span>Exam</span><select className="mt-1 w-full border rounded px-3 py-2" value={selectedExamId} onChange={e=>setSelectedExamId(e.target.value)}><option value="">Select exam...</option>{exams.map(x=><option key={x.id} value={x.id}>{x.code} - {x.name}</option>)}</select></label>
          <label className="text-sm block md:col-span-2"><span>Student</span><select className="mt-1 w-full border rounded px-3 py-2" value={studentId} onChange={e=>setStudentId(e.target.value)}><option value="">Select student...</option>{items.map(s=><option key={s.id} value={s.id}>{s.registration_number} - {s.name}</option>)}</select></label>
        </div>
        <button className="border rounded px-4 py-2 text-sm" onClick={register} disabled={!selectedExamId || !studentId}>Register Student</button>
        <div className="overflow-auto border rounded">
          <table className="min-w-full text-sm"><thead className="bg-slate-50"><tr>{["Reg No","Hall Ticket","Name","Status"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
          <tbody>{regs.map(r=>(<tr key={r.registration_id} className="border-b last:border-0"><td className="px-3 py-2">{r.registration_number}</td><td className="px-3 py-2">{r.hall_ticket_number}</td><td className="px-3 py-2">{r.name}</td><td className="px-3 py-2">{r.status}</td></tr>))}{!regs.length && <tr><td className="px-3 py-4 text-slate-500" colSpan={4}>No registered students for selected exam.</td></tr>}</tbody></table>
        </div>
      </div>
    </div>
  );
}

function Input(props: { label: string; value: string; onChange: (v: string) => void; type?: string; required?: boolean }) {
  return <label className="text-sm block"><span className="text-slate-700">{props.label}</span><input required={props.required} type={props.type || "text"} className="mt-1 w-full border rounded px-3 py-2" value={props.value} onChange={e => props.onChange(e.target.value)} /></label>;
}
