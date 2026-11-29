import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api, ApiError } from "../api";
import { useAuth } from "../auth";
import type { DocumentView } from "../types";

export default function DocumentsPage() {
  const { can } = useAuth();
  const [docs, setDocs] = useState<DocumentView[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [state, setState] = useState("");
  const [message, setMessage] = useState<{ kind: "ok" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const load = () => api<DocumentView[]>("/documents").then(setDocs).catch(() => setDocs([]));
  useEffect(() => { load(); }, []);

  async function upload(event: FormEvent) {
    event.preventDefault();
    if (!file) return;
    setBusy(true);
    setMessage(null);
    const body = new FormData();
    body.append("file", file);
    if (state.trim()) body.append("state", state.trim());
    try {
      const doc = await api<DocumentView>("/documents", { method: "POST", body });
      setMessage({
        kind: "ok",
        text: doc.record_id ? "Document processed. A record was created." : "Document processed.",
      });
      setFile(null);
      (document.getElementById("file-input") as HTMLInputElement | null)?.form?.reset();
      load();
    } catch (err) {
      setMessage({ kind: "error", text: err instanceof ApiError ? err.message : "Upload failed." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="page">
      <header className="page-head">
        <h1>Documents</h1>
        <p className="muted">Upload PDFs, scanned images or TXT files. Each is read, checked and stored once.</p>
      </header>

      {can("documents:write") && (
        <form className="upload" onSubmit={upload}>
          <label>
            Record file
            <input id="file-input" type="file" accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.txt"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)} required />
          </label>
          <label>
            State
            <input value={state} placeholder="Defaults to the deployment state"
              onChange={(e) => setState(e.target.value)} />
          </label>
          <button type="submit" disabled={!file || busy}>{busy ? "Processing…" : "Upload and process"}</button>
        </form>
      )}
      {message && <p className={message.kind === "error" ? "error" : "notice"} role="status">{message.text}</p>}

      <table>
        <thead>
          <tr><th>File</th><th>State</th><th>Status</th><th className="num">OCR</th><th>Uploaded</th><th>Record</th></tr>
        </thead>
        <tbody>
          {docs.map((d) => (
            <tr key={d.id}>
              <td>
                {d.filename}
                {d.error && <small className="error-text">{d.error}</small>}
              </td>
              <td>{d.state}</td>
              <td><span className={`doc-status doc-${d.status}`}>{d.status}</span></td>
              <td className="num">{d.ocr_confidence === null ? "—" : `${Math.round(d.ocr_confidence * 100)}%`}</td>
              <td className="num">{new Date(d.created_at).toLocaleDateString("en-IN")}</td>
              <td>{d.record_id ? <Link to={`/records/${d.record_id}`}>Open</Link> : "—"}</td>
            </tr>
          ))}
          {docs.length === 0 && (
            <tr><td colSpan={6} className="muted">No documents yet.</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
