import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Badge, money } from "../components.jsx";

const newKey = () => crypto.randomUUID();

export default function MakePayment() {
  const [form, setForm] = useState({ amount: "499.00", description: "Demo order" });
  // The key identifies ONE payment intent. It stays the same for every click/retry
  // of this intent and only changes when the user starts a new payment.
  const [key, setKey] = useState(newKey);
  const [log, setLog] = useState([]);   // every request we sent, with its result
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const body = (over = {}) => ({ amount: form.amount, currency: "INR", description: form.description, ...over });

  async function send(label, payload = body(), k = key) {
    try {
      const r = await api.pay(payload, k);
      return { label, code: r.status, id: r.data.id, status: r.data.status, replayed: r.replayed };
    } catch (e) {
      return { label, code: e.status || "ERR", note: e.message };
    }
  }
  async function run(fn) { setBusy(true); setErr(""); try { await fn(); } finally { setBusy(false); } }

  const payOnce = () => run(async () => {
    const r = await send("Pay click");
    setLog((l) => [...l, r]);
  });
  const rapid = () => run(async () => {
    const results = await Promise.all(Array.from({ length: 5 }, (_, i) => send(`Click ${i + 1}`)));
    setLog((l) => [...l, ...results]);
  });
  const changedAmount = () => run(async () => {
    const r = await send("Same key, amount + 1", body({ amount: (Number(form.amount) + 1).toFixed(2) }));
    setLog((l) => [...l, r]);
  });
  const reset = () => { setKey(newKey()); setLog([]); setErr(""); };

  const ids = new Set(log.filter((r) => r.id).map((r) => r.id));
  const created = log.filter((r) => r.code === 201).length;

  return (
    <>
      <div className="head"><h1>Make payment</h1></div>
      <div className="two">
        <div className="card">
          <label>Amount (INR)<input type="number" step="0.01" min="0.01" value={form.amount} onChange={set("amount")} /></label>
          <label>Description<input value={form.description} onChange={set("description")} maxLength={255} /></label>
          <p className="hint">Tip: put <code>fail</code> in the description for a declined payment, or <code>fail-once</code> to fail the first attempt and succeed on retry.</p>
          <label>Idempotency key (made in your browser)<input className="mono" readOnly value={key} /></label>
          {err && <div className="error">{err}</div>}
          <div className="row">
            <button disabled={busy} onClick={payOnce}>Pay {money(form.amount || 0)}</button>
            <button className="ghost" onClick={reset}>Start a new payment</button>
          </div>
        </div>

        <div className="card demo">
          <h2>Duplicate prevention demo</h2>
          <p>All requests below reuse the key above. The server must charge once.</p>
          <div className="row">
            <button disabled={busy} onClick={rapid}>Click Pay 5 times at once</button>
            <button disabled={busy} className="ghost" onClick={changedAmount}>Reuse key, change amount</button>
          </div>
          {log.length > 0 && (
            <>
              <table className="mini">
                <thead><tr><th>Request</th><th>HTTP</th><th>Result</th></tr></thead>
                <tbody>{log.map((r, i) => (
                  <tr key={i}>
                    <td>{r.label}</td>
                    <td><span className={`code c${r.code}`}>{r.code}</span></td>
                    <td>{r.id
                      ? <><Badge status={r.status} /> <small className="mono">{r.id.slice(0, 8)}</small> {r.replayed ? "replayed" : "new"}</>
                      : <small>{r.note}</small>}</td>
                  </tr>))}</tbody>
              </table>
              <div className="verdict">
                {log.length} requests sent → <b>{created}</b> payment created, <b>{ids.size}</b> unique transaction id.
                {ids.size === 1 && <> <Link to={`/payments/${[...ids][0]}`}>View it</Link></>}
              </div>
            </>
          )}
        </div>
      </div>
    </>
  );
}
