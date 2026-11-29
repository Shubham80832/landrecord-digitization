import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import StatusBadge from "../components/StatusBadge";
import type { LandRecordView, RecordStatus } from "../types";

const FILTERS: { value: "" | RecordStatus; label: string }[] = [
  { value: "", label: "All statuses" },
  { value: "pending_review", label: "Needs review" },
  { value: "auto_accepted", label: "Accepted" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Rejected" },
];

export default function RecordsPage({ queue = false }: { queue?: boolean }) {
  const [rows, setRows] = useState<LandRecordView[]>([]);
  const [status, setStatus] = useState<"" | RecordStatus>(queue ? "pending_review" : "");
  const [district, setDistrict] = useState("");
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setStatus(queue ? "pending_review" : "");
  }, [queue]);

  useEffect(() => {
    const params = new URLSearchParams({ limit: "100" });
    if (status) params.set("status", status);
    if (district.trim()) params.set("district", district.trim());
    if (q.trim()) params.set("q", q.trim());
    setLoading(true);
    const timer = setTimeout(() => {
      api<LandRecordView[]>(`/records?${params}`)
        .then(setRows)
        .catch(() => setRows([]))
        .finally(() => setLoading(false));
    }, 200);
    return () => clearTimeout(timer);
  }, [status, district, q]);

  return (
    <div className="page">
      <header className="page-head">
        <h1>{queue ? "Review queue" : "Records"}</h1>
        <p className="muted">
          {queue
            ? "Records with a low-confidence field or a failed check. Correct them, then approve or reject."
            : "Every land record extracted from an uploaded document."}
        </p>
      </header>

      <div className="filters">
        {!queue && (
          <label>Status
            <select value={status} onChange={(e) => setStatus(e.target.value as "" | RecordStatus)}>
              {FILTERS.map((f) => <option key={f.value} value={f.value}>{f.label}</option>)}
            </select>
          </label>
        )}
        <label>District
          <input value={district} onChange={(e) => setDistrict(e.target.value)} placeholder="Any" />
        </label>
        <label>Search
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)}
            placeholder="Owner, survey, khasra or village" />
        </label>
      </div>

      <table>
        <thead>
          <tr>
            <th>Survey / khasra</th><th>Village</th><th>District</th><th>Owner</th>
            <th className="num">Area (sq m)</th><th>Status</th><th>Issues</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td className="mono">
                <Link to={`/records/${r.id}`}>
                  {r.data.survey_number ?? "—"}
                  {r.data.khasra_number ? ` / ${r.data.khasra_number}` : ""}
                </Link>
              </td>
              <td>{r.data.village ?? "—"}</td>
              <td>{r.data.district ?? "—"}</td>
              <td>{r.data.owner_name ?? "—"}</td>
              <td className="num">{r.data.plot_area_sqm?.toLocaleString("en-IN") ?? "—"}</td>
              <td><StatusBadge status={r.status} /></td>
              <td className="num">{r.validation_errors.length || ""}</td>
            </tr>
          ))}
          {!loading && rows.length === 0 && (
            <tr><td colSpan={7} className="muted">Nothing matches these filters.</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
