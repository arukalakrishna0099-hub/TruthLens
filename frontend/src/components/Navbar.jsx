import { LogOut, Menu, ScanSearch, X } from "lucide-react";
import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

const LINKS = [
  ["/", "Home"], ["/analyzer", "News Analyzer"], ["/compare", "Headline Comparison"],
  ["/verify", "Source Verification"], ["/dashboard", "Analytics Dashboard"],
  ["/history", "Analysis History"], ["/about", "About Project"],
];

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const cls = ({ isActive }) =>
    `whitespace-nowrap rounded-lg px-2.5 py-2 text-[13px] font-medium transition ${isActive ? "bg-white/10 text-white" : "text-slate-300 hover:bg-white/5 hover:text-white"}`;
  const out = () => { logout(); setOpen(false); nav("/"); };

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-navy-900/85 backdrop-blur-lg">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6">
        <Link to="/" className="flex items-center gap-2 text-lg font-extrabold tracking-tight" onClick={() => setOpen(false)}>
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-gradient-to-br from-brand-blue to-brand-violet"><ScanSearch className="h-4 w-4" /></span>
          Truth<span className="text-violet-400">Lens</span>
        </Link>
        <nav className="hidden items-center gap-0.5 xl:flex" aria-label="Main">
          {LINKS.map(([to, label]) => <NavLink key={to} to={to} end={to === "/"} className={cls}>{label}</NavLink>)}
        </nav>
        <div className="hidden xl:block">
          {user ? (
            <button onClick={out} className="btn-ghost !py-2" title={user.email}><LogOut className="h-4 w-4" /> Logout</button>
          ) : <Link to="/login" className="btn-primary !py-2">Login / Register</Link>}
        </div>
        <button className="rounded-lg p-2 hover:bg-white/10 xl:hidden" onClick={() => setOpen(!open)} aria-label="Toggle menu" aria-expanded={open}>
          {open ? <X /> : <Menu />}
        </button>
      </div>
      {open && (
        <nav className="space-y-1 border-t border-white/10 px-4 pb-4 pt-2 xl:hidden" aria-label="Mobile">
          {LINKS.map(([to, label]) => <NavLink key={to} to={to} end={to === "/"} className={(s) => `block ${cls(s)}`} onClick={() => setOpen(false)}>{label}</NavLink>)}
          {user ? <button onClick={out} className="btn-ghost mt-2 w-full"><LogOut className="h-4 w-4" /> Logout ({user.name})</button>
            : <Link to="/login" className="btn-primary mt-2 w-full" onClick={() => setOpen(false)}>Login / Register</Link>}
        </nav>
      )}
    </header>
  );
}
