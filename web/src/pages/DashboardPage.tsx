import { useEffect, useState } from "react";
import { api } from "../api";
import StatusBadge, { LABELS } from "../components/StatusBadge";
import type { Dashboard, RecordStatus } from "../types";

const ORDER: RecordStatus[] = ["approved", "auto_accepted", "pending_review", "rejected"];

const pct = (value: number | null) => (value === null ? "—" : `${Math.round(value * 100)}%`);

export default function DashboardPage() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<Dashboard>("/dashboard").then(setData).catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="muted">Loading figures…</p>;

  const total = data.records_total || 1;

  return (
    <div className="page">
      <header className="page-head">
        <h1>Overview</h1>
        <p className="muted">
          {data.records_total} records from {data.documents_total} documents.
          {data.pending_review > 0 && <> <strong>{data.pending_review} waiting for a person to check.</strong></>}
        </p>
      </header>

      <section aria-labelledby="ledger">
        <h2 id="ledger">Register status</h2>
        <div className="ledger-bar" role="img"
          aria-label={ORDER.map((s) => `${LABELS[s]}: ${data.by_status[s]}`).join(", ")}>
          {ORDER.map((s) => (
            <span key={s} className={`seg seg-${s}`}
              style={{ width: `${(data.by_status[s] / total) * 100}%` }} />
          ))}
        </div>
        <ul className="ledger-key">
          {ORDER.map((s) => (
            <li key={s}>
              <StatusBadge status={s} /> <span className="num">{data.by_status[s]}</span>
            </li>
          ))}
        </ul>
      </section>

      <dl className="figures">
        <div><dt>Extraction accuracy</dt><dd>{pct(data.extraction_accuracy)}</dd>
          <small>Reviewed records that needed no correction</small></div>
        <div><dt>Average OCR confidence</dt><dd>{pct(data.avg_ocr_confidence)}</dd></div>
        <div><dt>Failed documents</dt><dd>{data.documents_failed}</dd></div>
        <div><dt>Waiting for review</dt><dd>{data.pending_review}</dd></div>
      </dl>

      <div className="two-col">
        <section aria-labelledby="districts">
          <h2 id="districts">Progress by district</h2>
          {data.by_district.length === 0 ? (
            <p className="muted">No records yet. Upload a document to start.</p>
          ) : (
            <table>
              <thead><tr><th>State</th><th>District</th><th className="num">Records</th><th>Ready</th></tr></thead>
              <tbody>
                {data.by_district.map((d) => (
                  <tr key={`${d.state}-${d.district}`}>
                    <td>{d.state ?? "—"}</td>
                    <td>{d.district ?? "Unassigned"}</td>
                    <td className="num">{d.total}</td>
                    <td>
                      <span className="meter" aria-hidden="true">
                        <span style={{ width: `${(d.ready / Math.max(d.total, 1)) * 100}%` }} />
                      </span>
                      <span className="num small">{pct(d.total ? d.ready / d.total : null)}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section aria-labelledby="errors">
          <h2 id="errors">Most common checks</h2>
          {data.top_errors.length === 0 ? (
            <p className="muted">No open validation issues.</p>
          ) : (
            <ol className="error-list">
              {data.top_errors.map((e) => (
                <li key={e.message}><span className="num">{e.count}</span> {e.message}</li>
              ))}
            </ol>
          )}
        </section>
      </div>
    </div>
  );
}
