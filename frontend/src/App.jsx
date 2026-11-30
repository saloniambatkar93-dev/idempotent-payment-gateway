import { Navigate, NavLink, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth.jsx";
import AuthPage from "./pages/AuthPage.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import MakePayment from "./pages/MakePayment.jsx";
import History from "./pages/History.jsx";
import Details from "./pages/Details.jsx";
import Admin from "./pages/Admin.jsx";

function Shell({ children }) {
  const { user, logout } = useAuth();
  return (
    <div className="shell">
      <aside className="side">
        <div className="brand">Once<span>Pay</span></div>
        <nav>
          <NavLink to="/" end>Dashboard</NavLink>
          <NavLink to="/pay">Make payment</NavLink>
          <NavLink to="/history">Transactions</NavLink>
          {user.is_admin && <NavLink to="/admin">Admin</NavLink>}
        </nav>
        <div className="who">
          <div>{user.full_name}</div><small>{user.email}</small>
          <button className="ghost" onClick={logout}>Log out</button>
        </div>
      </aside>
      <main>{children}</main>
    </div>
  );
}

export default function App() {
  const { user } = useAuth();
  if (!user) return <Routes><Route path="*" element={<AuthPage />} /></Routes>;
  return (
    <Shell>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/pay" element={<MakePayment />} />
        <Route path="/history" element={<History />} />
        <Route path="/payments/:id" element={<Details />} />
        <Route path="/admin" element={user.is_admin ? <Admin /> : <Navigate to="/" />} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
    </Shell>
  );
}
