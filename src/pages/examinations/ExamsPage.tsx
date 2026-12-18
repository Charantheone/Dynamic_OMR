import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { Exam } from "@/types/app";

const empty: Partial<Exam> = { name: "", code: "", academic_year: "", total_marks: 100, total_questions: 50, sections_count: 1, status: "draft", instructions: "" };

export function ExamsPage() {
  const [items, setItems] = useState<Exam[]>([]);
  const [form, setForm] = useState<Partial<Exam>>(empty);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const load = async () => { try { setItems(await api.listExams()); } catch (e: any) { setError(e.message); } };
  useEffect(() => { load(); }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setError(""); setMsg("");
    try {
      if (editingId) await api.updateExam(editingId, form); else await api.createExam(form);
      setForm(empty); setEditingId(null); await load(); setMsg("Saved.");
    } catch (e: any) { setError(e.message); }
  };
  const edit = (x: Exam) => { setEditingId(x.id); setForm({ ...x }); };
  const del = async (id: string) => { if (!confirm("Delete exam?")) return; try { await api.deleteExam(id); await load(); } catch (e: any) { setError(e.message); } };

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">Examinations</h1><p className="text-slate-600 text-sm">Create and manage examinations.</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}
      <form onSubmit={save} className="bg-white border border-slate-200 rounded p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
        <Input label="Name" value={form.name || ""} onChange={v => setForm({ ...form, name: v })} required />
        <Input label="Code" value={form.code || ""} onChange={v => setForm({ ...form, code: v })} required />
        <Input label="Academic Year" value={form.academic_year || ""} onChange={v => setForm({ ...form, academic_year: v })} />
        <Input label="Total Marks" type="number" value={String(form.total_marks ?? 0)} onChange={v => setForm({ ...form, total_marks: Number(v) })} />
        <Input label="Total Questions" type="number" value={String(form.total_questions ?? 0)} onChange={v => setForm({ ...form, total_questions: Number(v) })} />
        <Input label="Status" value={form.status || "draft"} onChange={v => setForm({ ...form, status: v })} />
        <div className="md:col-span-3 flex gap-2">
          <button className="bg-brand-700 text-white rounded px-4 py-2 text-sm">{editingId ? "Update Exam" : "Create Exam"}</button>
          {editingId && <button type="button" className="border rounded px-4 py-2 text-sm" onClick={() => { setEditingId(null); setForm(empty); }}>Cancel</button>}
        </div>
      </form>
      <div className="bg-white border border-slate-200 rounded overflow-auto">
        <table className="min-w-full text-sm">
          <thead className="bg-slate-50 text-slate-600"><tr>{["Code","Name","Year","Questions","Marks","Status","Actions"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
          <tbody>
            {items.map(x => (
              <tr key={x.id} className="border-b last:border-0">
                <td className="px-3 py-2">{x.code}</td><td className="px-3 py-2">{x.name}</td><td className="px-3 py-2">{x.academic_year}</td>
                <td className="px-3 py-2">{x.total_questions}</td><td className="px-3 py-2">{x.total_marks}</td><td className="px-3 py-2">{x.status}</td>
                <td className="px-3 py-2 space-x-2"><button className="text-blue-700" onClick={()=>edit(x)}>Edit</button><button className="text-red-700" onClick={()=>del(x.id)}>Delete</button></td>
              </tr>
            ))}
            {!items.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={7}>No exams yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Input(props: { label: string; value: string; onChange: (v: string) => void; type?: string; required?: boolean }) {
  return <label className="text-sm block"><span className="text-slate-700">{props.label}</span><input required={props.required} type={props.type || "text"} className="mt-1 w-full border rounded px-3 py-2" value={props.value} onChange={e => props.onChange(e.target.value)} /></label>;
}
