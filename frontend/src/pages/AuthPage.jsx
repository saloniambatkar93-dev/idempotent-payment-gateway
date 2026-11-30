import { useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";

export default function AuthPage() {
  const { login } = useAuth();
  const [mode, setMode] = useState("login");
  const [f, setF] = useState({ full_name: "", email: "", password: "" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault(); setErr(""); setBusy(true);
    try {
      if (mode === "register") await api.register(f);
      await login(f.email, f.password);
    } catch (ex) { setErr(ex.message); } finally { setBusy(false); }
  }

  return (
    <div className="auth">
      <div className="auth-intro">
        <div className="brand big">Once<span>Pay</span></div>
        <h1>Click Pay five times. Get charged once.</h1>
        <p>A payment simulator that shows how idempotency keys, PostgreSQL constraints and Redis stop duplicate transactions. No real money moves.</p>
      </div>
      <form className="card auth-form" onSubmit={submit}>
        <h2>{mode === "login" ? "Log in" : "Create account"}</h2>
        {mode === "register" && <label>Full name<input required minLength={2} value={f.full_name} onChange={set("full_name")} /></label>}
        <label>Email<input type="email" required value={f.email} onChange={set("email")} /></label>
        <label>Password<input type="password" required minLength={8} value={f.password} onChange={set("password")} /></label>
        {err && <div className="error">{err}</div>}
        <button disabled={busy}>{busy ? "Please wait…" : mode === "login" ? "Log in" : "Create account"}</button>
        <button type="button" className="ghost" onClick={() => { setMode(mode === "login" ? "register" : "login"); setErr(""); }}>
          {mode === "login" ? "New here? Create an account" : "Have an account? Log in"}
        </button>
      </form>
    </div>
  );
}
