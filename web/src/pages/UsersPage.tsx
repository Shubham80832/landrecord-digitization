import { useEffect, useState, type FormEvent } from "react";
import { api, ApiError, json } from "../api";
import { useAuth } from "../auth";
import type { Role, User } from "../types";

const ROLES: Role[] = ["admin", "operator", "reviewer", "viewer"];

export default function UsersPage() {
  const { user: me } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [form, setForm] = useState({ email: "", full_name: "", password: "", role: "viewer" as Role, district: "" });
  const [message, setMessage] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  const load = () => api<User[]>("/users").then(setUsers);
  useEffect(() => { load().catch(() => setUsers([])); }, []);

  async function create(event: FormEvent) {
    event.preventDefault();
    try {
      await api<User>("/users", json({ ...form, district: form.district.trim() || null }));
      setMessage({ kind: "ok", text: `Created ${form.email}. Share the password through a secure channel.` });
      setForm({ email: "", full_name: "", password: "", role: "viewer", district: "" });
      load();
    } catch (err) {
      setMessage({ kind: "error", text: err instanceof ApiError ? err.message : "Could not create the user." });
    }
  }

  async function toggle(target: User) {
    try {
      await api<User>(`/users/${target.id}`, { ...json({ is_active: !target.is_active }), method: "PATCH" });
      load();
    } catch (err) {
      setMessage({ kind: "error", text: err instanceof ApiError ? err.message : "Could not update the user." });
    }
  }

  return (
    <div className="page">
      <header className="page-head">
        <h1>Users</h1>
        <p className="muted">Admins manage accounts. Operators upload, reviewers decide, viewers read.</p>
      </header>

      <form className="upload user-form" onSubmit={create}>
        <label>Email<input type="email" required value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
        <label>Full name<input required value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></label>
        <label>Temporary password<input type="password" required minLength={12} value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
        <label>Role
          <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value as Role })}>
            {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
        </label>
        <label>District (optional)<input value={form.district}
          onChange={(e) => setForm({ ...form, district: e.target.value })} /></label>
        <button type="submit">Add user</button>
      </form>
      {message && <p className={message.kind === "error" ? "error" : "notice"} role="status">{message.text}</p>}

      <table>
        <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>District</th><th>Status</th><th /></tr></thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.id}>
              <td>{u.full_name}</td>
              <td>{u.email}</td>
              <td>{u.role}</td>
              <td>{u.district ?? "All"}</td>
              <td>{u.is_active ? "Active" : "Disabled"}</td>
              <td>
                {u.id !== me?.id && (
                  <button className="secondary" onClick={() => toggle(u)}>
                    {u.is_active ? "Disable" : "Enable"}
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
