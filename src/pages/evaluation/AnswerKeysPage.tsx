import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { Exam } from "@/types/app";

export function AnswerKeysPage() {
  const [exams, setExams] = useState<Exam[]>([]); const [examId, setExamId] = useState(""); const [keys, setKeys] = useState<any[]>([]);
  const [name, setName] = useState(""); const [answerText, setAnswerText] = useState(""); const [selected, setSelected] = useState<any>(null);
  const [msg, setMsg] = useState(""); const [error, setError] = useState(""); const [busy, setBusy] = useState(false);

  const load = async (eid: string) => { if (!eid) return; const ks = await api.listAnswerKeys(eid); setKeys(ks); if (ks[0]) view(ks[0].id); else setSelected(null); };
  const view = async (id: string) => { try { setSelected(await api.getAnswerKey(id)); } catch (e:any) { setError(e.message); } };
  useEffect(() => { api.listExams().then(ex=>{ setExams(ex); if(ex[0]) setExamId(ex[0].id); }).catch((e:any)=>setError(e.message)); }, []);
  useEffect(() => { if (examId) load(examId).catch((e:any)=>setError(e.message)); }, [examId]);

  const create = async () => {
    setError(""); setMsg(""); setBusy(true);
    try {
      const items = answerText.split(/[\s,;]+/).filter(Boolean).map((v,i)=>({ question_number:i+1, correct_option:v.toUpperCase().slice(0,1), marks:1 }));
      if (!items.length) throw new Error("Enter answer key values (e.g. A B C D ...)");
      const r = await api.createAnswerKey({ exam_id: examId, name: name || `Answer Key ${new Date().toLocaleString()}`, items });
      setAnswerText(""); setName(""); setMsg(`Answer key created (${items.length} questions).`);
      await load(examId); await view(r.id);
    } catch(e:any){ setError(e.message); } finally { setBusy(false); }
  };

  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">Answer Keys</h1><p className="text-slate-600 text-sm">Create and review versioned answer keys per examination.</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}
      <div className="bg-white border border-slate-200 rounded p-4 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <label className="text-sm block md:col-span-2"><span>Exam</span><select className="mt-1 w-full border rounded px-3 py-2" value={examId} onChange={e=>setExamId(e.target.value)}>{exams.map(x=><option key={x.id} value={x.id}>{x.code} - {x.name}</option>)}</select></label>
        <label className="text-sm block md:col-span-2"><span>Name</span><input className="mt-1 w-full border rounded px-3 py-2" value={name} onChange={e=>setName(e.target.value)} placeholder="e.g. Midterm Key A" /></label>
        <label className="text-sm block md:col-span-4"><span>Answers (space/comma separated, in question order)</span><textarea className="mt-1 w-full border rounded px-3 py-2 h-24 font-mono text-xs" value={answerText} onChange={e=>setAnswerText(e.target.value)} placeholder="A B C D A B ..." /></label>
        <div className="md:col-span-4"><button className="bg-brand-700 text-white rounded px-4 py-2 text-sm disabled:opacity-60" disabled={busy || !examId} onClick={create}>{busy?"Saving...":"Create Answer Key"}</button></div>
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded overflow-auto">
          <div className="px-3 py-2 border-b font-medium text-sm">Answer keys</div>
          <table className="min-w-full text-sm"><thead className="bg-slate-50"><tr>{["Name","Created","Action"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
            <tbody>{keys.map(k=>(<tr key={k.id} className={`border-b last:border-0 ${selected?.id===k.id?"bg-blue-50":""}`}><td className="px-3 py-2">{k.name}</td><td className="px-3 py-2 whitespace-nowrap">{new Date(k.created_at).toLocaleString()}</td><td className="px-3 py-2"><button className="text-brand-700 underline text-xs" onClick={()=>view(k.id)}>View</button></td></tr>))}{!keys.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={3}>No answer keys.</td></tr>}</tbody>
          </table>
        </div>
        <div className="bg-white border border-slate-200 rounded p-4">
          <div className="font-medium text-sm mb-2">Selected key</div>
          {selected ? <div className="text-xs flex flex-wrap gap-2 max-h-72 overflow-auto">{(selected.items||[]).map((it:any)=>(<span key={it.question_number} className="border rounded px-2 py-1">Q{it.question_number}: <b>{it.correct_option}</b></span>))}</div> : <div className="text-sm text-slate-500">Select an answer key.</div>}
        </div>
      </div>
    </div>
  );
}
