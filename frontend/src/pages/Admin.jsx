import { useEffect, useState } from "react";
import { api } from "../api.js";
import { PaymentTable, Stats } from "../components.jsx";

export default function Admin() {
  const [s, setS] = useState(null);
  const [rows, setRows] = useState([]);
  const [status, setStatus] = useState("");
  const [err, setErr] = useState("");
  useEffect(() => {
    Promise.all([api.adminStats(), api.adminTransactions(status)])
      .then(([a, b]) => { setS(a.data); setRows(b.data); }).catch((e) => setErr(e.message));
  }, [status]);
  return (
    <>
      <div className="head"><h1>Admin: all transactions</h1>
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          {["PENDING", "PROCESSING", "SUCCESS", "FAILED"].map((x) => <option key={x}>{x}</option>)}
        </select></div>
      {err && <div className="error">{err}</div>}
      <Stats s={s} />
      <div className="card"><PaymentTable rows={rows} admin /></div>
    </>
  );
}
