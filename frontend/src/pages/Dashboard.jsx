import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { PaymentTable, Stats } from "../components.jsx";

export default function Dashboard() {
  const [s, setS] = useState(null);
  const [rows, setRows] = useState([]);
  const [err, setErr] = useState("");
  useEffect(() => {
    Promise.all([api.summary(), api.list()])
      .then(([a, b]) => { setS(a.data); setRows(b.data.slice(0, 5)); })
      .catch((e) => setErr(e.message));
  }, []);
  return (
    <>
      <div className="head"><h1>Dashboard</h1><Link className="btn" to="/pay">Make payment</Link></div>
      {err && <div className="error">{err}</div>}
      <Stats s={s} />
      <h2>Recent transactions</h2>
      <div className="card"><PaymentTable rows={rows} /></div>
    </>
  );
}
