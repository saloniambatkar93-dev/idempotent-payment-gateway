import { useEffect, useState } from "react";
import { api } from "../api.js";
import { PaymentTable } from "../components.jsx";

export default function History() {
  const [rows, setRows] = useState([]);
  const [status, setStatus] = useState("");
  useEffect(() => { api.list(status).then((r) => setRows(r.data)); }, [status]);
  return (
    <>
      <div className="head">
        <h1>Transaction history</h1>
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>
          {["PENDING", "PROCESSING", "SUCCESS", "FAILED"].map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>
      <div className="card"><PaymentTable rows={rows} /></div>
    </>
  );
}
