import { LogIn, UserPlus } from "lucide-react";
import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { ErrorBox } from "../components/ui";
import { useAction } from "../hooks/useAsync";
import { useAuth } from "../hooks/useAuth";

export default function Login() {
  const { user, login, register } = useAuth();
  const nav = useNavigate();
  const dest = useLocation().state?.from || "/analyzer";
  const [mode, setMode] = useState("login");
  const [f, setF] = useState({ name: "", email: "", password: "" });
  const [localErr, setLocalErr] = useState("");
  const act = useAction(async () => {
    await (mode === "login" ? login({ email: f.email, password: f.password })
      : register({ name: f.name, email: f.email, password: f.password }));
    nav(dest, { replace: true });
  });
  if (user) return <Navigate to={dest} replace />;
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const submit = (e) => {
    e.preventDefault();
    setLocalErr("");
    if (mode === "register" && f.password.length < 8) return setLocalErr("Password must be at least 8 characters.");
    act.run();
  };
  return (
    <div className="mx-auto mt-8 max-w-md animate-fade-up">
      <div className="card">
        <div className="mb-5 grid grid-cols-2 rounded-xl bg-navy-900 p-1">
          {[["login", "Login", LogIn], ["register", "Register", UserPlus]].map(([m, label, Icon]) => (
            <button key={m} type="button" onClick={() => { setMode(m); setLocalErr(""); }}
              className={`flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-semibold transition ${mode === m ? "bg-gradient-to-r from-brand-blue to-brand-violet" : "text-slate-400 hover:text-white"}`}>
              <Icon className="h-4 w-4" /> {label}</button>))}
        </div>
        <form onSubmit={submit} className="space-y-4" noValidate>
          {mode === "register" && <div><label className="label" htmlFor="name">Name</label>
            <input id="name" className="input" value={f.name} onChange={set("name")} required maxLength={120} autoComplete="name" /></div>}
          <div><label className="label" htmlFor="email">Email</label>
            <input id="email" type="email" className="input" value={f.email} onChange={set("email")} required autoComplete="email" /></div>
          <div><label className="label" htmlFor="password">Password</label>
            <input id="password" type="password" className="input" value={f.password} onChange={set("password")} required
              minLength={mode === "register" ? 8 : 1} maxLength={72} autoComplete={mode === "login" ? "current-password" : "new-password"} />
            {mode === "register" && <p className="mt-1 text-xs text-slate-500">At least 8 characters.</p>}</div>
          <ErrorBox message={localErr || act.error} />
          <button className="btn-primary w-full" disabled={act.loading}>{act.loading ? "Please wait…" : mode === "login" ? "Login" : "Create account"}</button>
        </form>
      </div>
    </div>
  );
}
