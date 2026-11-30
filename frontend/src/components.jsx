import { Link } from "react-router-dom";

export const money = (v, cur = "INR") =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: cur }).format(Number(v));
export const when = (iso) => new Date(iso).toLocaleString();

export const Badge = ({ status }) => <span className={`badge ${status.toLowerCase()}`}>{status}</span>;

export function Stats({ s }) {
  if (!s) return null;
  return (
    <div className="stats">
      <div><b>{s.total_transactions}</b><span>Total transactions</span></div>
      <div><b>{s.successful}</b><span>Successful</span></div>
      <div><b>{s.failed}</b><span>Failed</span></div>
      <div><b>{money(s.total_amount)}</b><span>Collected (successful)</span></div>
    </div>
  );
}

export function PaymentTable({ rows, admin }) {
  if (!rows.length) return <p className="empty">No transactions yet. Make a payment to see it here.</p>;
  return (
    <div className="scroll">
      <table>
        <thead><tr>{admin && <th>User</th>}<th>Date</th><th>Description</th><th>Amount</th><th>Status</th><th>Attempts</th><th></th></tr></thead>
        <tbody>
          {rows.map((p) => (
            <tr key={p.id}>
              {admin && <td>{p.user_email}</td>}
              <td>{when(p.created_at)}</td>
              <td>{p.description || "—"}</td>
              <td className="num">{money(p.amount, p.currency)}</td>
              <td><Badge status={p.status} /></td>
              <td className="num">{p.attempt_count}</td>
              <td><Link to={`/payments/${p.id}`}>Details</Link></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
