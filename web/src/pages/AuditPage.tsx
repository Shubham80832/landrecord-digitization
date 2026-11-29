import { useEffect, useState } from "react";
import { api } from "../api";
import type { AuditEvent } from "../types";

export default function AuditPage() {
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<AuditEvent[]>("/audit?limit=200").then(setEvents).catch((e: Error) => setError(e.message));
  }, []);

  return (
    <div className="page">
      <header className="page-head">
        <h1>Audit trail</h1>
        <p className="muted">Every upload, correction, decision and export, newest first.</p>
      </header>
      {error && <p className="error">{error}</p>}
      <table>
        <thead><tr><th>When</th><th>Action</th><th>Entity</th><th>Detail</th></tr></thead>
        <tbody>
          {events.map((e) => (
            <tr key={e.id}>
              <td className="num">{new Date(e.created_at).toLocaleString("en-IN")}</td>
              <td className="mono">{e.action}</td>
              <td className="mono">{e.entity}{e.entity_id ? ` ${e.entity_id.slice(0, 8)}` : ""}</td>
              <td className="small mono">{Object.keys(e.detail).length ? JSON.stringify(e.detail) : "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
