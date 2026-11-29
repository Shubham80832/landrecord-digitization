import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, json } from "../api";
import { useAuth } from "../auth";
import StatusBadge from "../components/StatusBadge";
import type { LandRecordView, RecordFields } from "../types";

const CONFIDENCE_FLOOR = 0.85;

const FIELDS: { key: keyof RecordFields; label: string; numeric?: boolean }[] = [
  { key: "state", label: "State" },
  { key: "district", label: "District" },
  { key: "tehsil", label: "Tehsil" },
  { key: "village", label: "Village" },
  { key: "survey_number", label: "Survey number" },
  { key: "khasra_number", label: "Khasra number" },
  { key: "khata_number", label: "Khata number" },
  { key: "plot_area_sqm", label: "Plot area (sq m)", numeric: true },
  { key: "land_classification", label: "Land classification" },
  { key: "owner_name", label: "Owner name" },
  { key: "ownership_type", label: "Ownership type" },
  { key: "mutation_reference", label: "Mutation reference" },
  { key: "registration_number", label: "Registration number" },
];

type Draft = Record<keyof RecordFields, string>;

const toDraft = (record: LandRecordView): Draft =>
  Object.fromEntries(FIELDS.map(({ key }) => [key, record.data[key]?.toString() ?? ""])) as Draft;

export default function RecordDetailPage() {
  const { id = "" } = useParams();
  const { can } = useAuth();
  const [record, setRecord] = useState<LandRecordView | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [note, setNote] = useState("");
  const [message, setMessage] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  const load = () =>
    api<LandRecordView>(`/records/${id}`).then((r) => {
      setRecord(r);
      setDraft(toDraft(r));
    });

  useEffect(() => {
    load().catch((e: Error) => setMessage({ kind: "error", text: e.message }));
  }, [id]);

  if (!record || !draft) return message ? <p className="error">{message.text}</p> : <p className="muted">Loading record…</p>;

  const closed = record.status === "approved" || record.status === "rejected";
  const editable = can("records:write") && !closed;
  const canDecide = can("records:decide") && !closed;

  async function save() {
    const changes: Partial<Record<keyof RecordFields, string | number | null>> = {};
    for (const { key, numeric } of FIELDS) {
      const before = record!.data[key]?.toString() ?? "";
      const after = (draft![key] ?? "").trim();
      if (before !== after) {
        changes[key] = after === "" ? null : numeric ? Number(after) : after;
      }
    }
    if (Object.keys(changes).length === 0) {
      setMessage({ kind: "ok", text: "No changes to save." });
      return;
    }
    try {
      const updated = await api<LandRecordView>(`/records/${id}`, { ...json(changes), method: "PATCH" });
      setRecord(updated);
      setDraft(toDraft(updated));
      setMessage({ kind: "ok", text: "Corrections saved. Checks have been run again." });
    } catch (err) {
      setMessage({ kind: "error", text: err instanceof ApiError ? err.message : "Could not save." });
    }
  }

  async function decide(decision: "approve" | "reject") {
    try {
      const updated = await api<LandRecordView>(`/records/${id}/decision`, {
        method: "POST", ...json({ decision, note: note.trim() || null }),
      });
      setRecord(updated);
      setDraft(toDraft(updated));
      setMessage({
        kind: "ok",
        text: decision === "approve" ? "Record approved. It is ready to export." : "Record rejected.",
      });
    } catch (err) {
      setMessage({ kind: "error", text: err instanceof ApiError ? err.message : "Could not record the decision." });
    }
  }

  const lowConfidence = Object.entries(record.field_confidence).filter(([, c]) => c < CONFIDENCE_FLOOR);

  return (
    <div className="page">
      <Link to="/records" className="back">← Records</Link>
      <header className="page-head split">
        <div>
          <h1 className="mono">{record.data.survey_number ?? "Record"}
            {record.data.khasra_number ? ` / ${record.data.khasra_number}` : ""}</h1>
          <p className="muted">
            {record.data.village ?? "No village"}, {record.data.district ?? "no district"} ·
            from <em>{record.source_document}</em>
          </p>
        </div>
        <StatusBadge status={record.status} />
      </header>

      {record.validation_errors.length > 0 && (
        <section className="issues" aria-labelledby="issues">
          <h2 id="issues">Checks to resolve</h2>
          <ul>{record.validation_errors.map((e) => <li key={e}>{e}</li>)}</ul>
        </section>
      )}
      {lowConfidence.length > 0 && (
        <p className="notice">
          Read with low confidence (below {Math.round(CONFIDENCE_FLOOR * 100)}%):{" "}
          {lowConfidence.map(([k]) => FIELDS.find((f) => f.key === k)?.label ?? k).join(", ")}. Check against the source.
        </p>
      )}

      <form className="fields" onSubmit={(e) => e.preventDefault()}>
        {FIELDS.map(({ key, label, numeric }) => {
          const conf = record.field_confidence[key];
          const flagged = conf !== undefined && conf < CONFIDENCE_FLOOR;
          return (
            <label key={key} className={flagged ? "flagged" : undefined}>
              <span>
                {label}
                {conf !== undefined && <small className="num">{Math.round(conf * 100)}%</small>}
              </span>
              <input
                value={draft[key]}
                disabled={!editable}
                inputMode={numeric ? "decimal" : undefined}
                onChange={(e) => setDraft({ ...draft, [key]: e.target.value })}
              />
            </label>
          );
        })}
      </form>

      {message && <p className={message.kind === "error" ? "error" : "notice"} role="status">{message.text}</p>}

      <div className="actions">
        {editable && <button onClick={save}>Save corrections</button>}
        {canDecide && (
          <>
            <input className="note" placeholder="Note for the audit trail (optional)" value={note}
              onChange={(e) => setNote(e.target.value)} aria-label="Decision note" />
            <button onClick={() => decide("approve")} disabled={record.validation_errors.length > 0}>Approve</button>
            <button className="secondary" onClick={() => decide("reject")}>Reject</button>
          </>
        )}
        {!editable && !closed && <p className="muted">You can view this record but not change it.</p>}
        {closed && <p className="muted">This record has a final decision.</p>}
      </div>
    </div>
  );
}
