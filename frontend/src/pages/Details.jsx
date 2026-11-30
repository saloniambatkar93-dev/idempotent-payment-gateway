import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api.js";
import { Badge, money, when } from "../components.jsx";

export default function Details() {
  const { id } = useParams();
  const [p, setP] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const load = () => api.get(id).then((r) => setP(r.data)).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, [id]);

  async function retry() {
    setBusy(true); setErr("");
    try { await api.retry(id); await load(); } catch (e) { setErr(e.message); } finally { setBusy(false); }
  }
  if (!p) return err ? <div className="error">{err}</div> : <p>Loading…</p>;
  return (
    <>
      <div className="head"><h1>Transaction details</h1>
        {p.status === "FAILED" && <button onClick={retry} disabled={busy}>{busy ? "Retrying…" : "Retry this payment"}</button>}
      </div>
      {err && <div className="error">{err}</div>}
      <div className="card grid2">
        <dl>
          <dt>Payment ID</dt><dd className="mono">{p.id}</dd>
          <dt>Idempotency key</dt><dd className="mono">{p.idempotency_key}</dd>
          <dt>Amount</dt><dd>{money(p.amount, p.currency)}</dd>
          <dt>Description</dt><dd>{p.description || "—"}</dd>
        </dl>
        <dl>
          <dt>Status</dt><dd><Badge status={p.status} /></dd>
          <dt>Attempts</dt><dd>{p.attempt_count}</dd>
          <dt>Created</dt><dd>{when(p.created_at)}</dd>
          <dt>Last updated</dt><dd>{when(p.updated_at)}</dd>
          {p.failure_reason && <><dt>Failure reason</dt><dd>{p.failure_reason}</dd></>}
        </dl>
      </div>
      <h2>Audit trail</h2>
      <div className="card"><ol className="timeline">
        {p.logs.map((l, i) => (
          <li key={i}><b>{l.event.replaceAll("_", " ").toLowerCase()}</b>
            <span>{l.from_status ? `${l.from_status} → ` : ""}{l.to_status}{l.message ? ` · ${l.message}` : ""}</span>
            <small>{when(l.created_at)}</small></li>
        ))}
      </ol></div>
    </>
  );
}
