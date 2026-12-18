import { useEffect, useState } from "react";
import { api } from "@/services/api";
import type { User } from "@/types/app";

export function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [form, setForm] = useState({ username: "", full_name: "", password: "", role: "operator" as User["role"], is_active: true });
  const [error, setError] = useState(""); const [msg, setMsg] = useState("");
  const load = async () => { try { setUsers(await api.listUsers()); } catch (e: any) { setError(e.message); } };
  useEffect(() => { load(); }, []);
  const save = async (e: React.FormEvent) => {
    e.preventDefault(); setError(""); setMsg("");
    try { await api.createUser(form); setForm({ username: "", full_name: "", password: "", role: "operator", is_active: true }); setMsg("User created."); await load(); } catch (e: any) { setError(e.message); }
  };
  return (
    <div className="space-y-4">
      <div><h1 className="text-2xl font-semibold">Users</h1><p className="text-slate-600 text-sm">Admin user/role management (foundation).</p></div>
      {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{error}</div>}
      {msg && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded p-2">{msg}</div>}
      <form onSubmit={save} className="bg-white border border-slate-200 rounded p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
        <label className="text-sm block"><span>Username</span><input className="mt-1 w-full border rounded px-3 py-2" value={form.username} onChange={e=>setForm({...form,username:e.target.value})} required /></label>
        <label className="text-sm block"><span>Full name</span><input className="mt-1 w-full border rounded px-3 py-2" value={form.full_name} onChange={e=>setForm({...form,full_name:e.target.value})} /></label>
        <label className="text-sm block"><span>Password</span><input type="password" className="mt-1 w-full border rounded px-3 py-2" value={form.password} onChange={e=>setForm({...form,password:e.target.value})} required /></label>
        <label className="text-sm block"><span>Role</span><select className="mt-1 w-full border rounded px-3 py-2" value={form.role} onChange={e=>setForm({...form,role:e.target.value as User["role"]})}><option value="admin">admin</option><option value="operator">operator</option><option value="viewer">viewer</option></select></label>
        <div className="md:col-span-3"><button className="bg-brand-700 text-white rounded px-4 py-2 text-sm">Create User</button></div>
      </form>
      <div className="bg-white border border-slate-200 rounded overflow-auto">
        <table className="min-w-full text-sm"><thead className="bg-slate-50 text-slate-600"><tr>{["Username","Name","Role","Active"].map(h=><th key={h} className="text-left px-3 py-2 border-b">{h}</th>)}</tr></thead>
          <tbody>{users.map(u=>(<tr key={u.id} className="border-b last:border-0"><td className="px-3 py-2">{u.username}</td><td className="px-3 py-2">{u.full_name}</td><td className="px-3 py-2">{u.role}</td><td className="px-3 py-2">{u.is_active?"Yes":"No"}</td></tr>))}{!users.length && <tr><td className="px-3 py-6 text-slate-500" colSpan={4}>No users or insufficient permission.</td></tr>}</tbody>
        </table>
      </div>
    </div>
  );
}
