import { AlertTriangle, Loader2, ShieldAlert } from "lucide-react";

export function Spinner({ label = "Loading…", className = "" }) {
  return (
    <div role="status" className={`flex items-center justify-center gap-3 py-10 text-slate-400 ${className}`}>
      <Loader2 className="h-5 w-5 animate-spin text-brand-blue" /> <span className="text-sm">{label}</span>
    </div>
  );
}

export function ErrorBox({ message, onRetry }) {
  if (!message) return null;
  return (
    <div role="alert" className="flex items-start gap-3 rounded-xl border border-red-400/30 bg-red-500/10 p-4 text-sm text-red-200">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <div className="flex-1">{message}</div>
      {onRetry && <button onClick={onRetry} className="font-semibold underline">Retry</button>}
    </div>
  );
}

export function EmptyState({ icon: Icon = ShieldAlert, title, children }) {
  return (
    <div className="card flex flex-col items-center gap-3 py-12 text-center">
      <Icon className="h-10 w-10 text-slate-500" />
      <h3 className="text-lg font-semibold">{title}</h3>
      <div className="muted max-w-md">{children}</div>
    </div>
  );
}

const RISK_STYLE = {
  "Low Risk": "border-emerald-400/40 bg-emerald-500/15 text-emerald-300",
  "Medium Risk": "border-amber-400/40 bg-amber-500/15 text-amber-300",
  "High Risk": "border-red-400/40 bg-red-500/15 text-red-300",
};
export const RISK_COLOR = { "Low Risk": "#34d399", "Medium Risk": "#fbbf24", "High Risk": "#f87171" };

export function RiskBadge({ level, big }) {
  return <span className={`chip ${RISK_STYLE[level] || ""} ${big ? "!px-4 !py-1.5 !text-sm !font-bold" : ""}`}>{level}</span>;
}

export function Meter({ value, color = "#3b82f6", label }) {
  const v = Math.max(0, Math.min(100, value));
  return (
    <div aria-label={label}>
      <div className="h-2.5 overflow-hidden rounded-full bg-white/10">
        <div className="h-full rounded-full transition-all duration-700" style={{ width: `${v}%`, background: color }} />
      </div>
    </div>
  );
}

export function PageHeader({ icon: Icon, title, subtitle }) {
  return (
    <div className="mb-6 animate-fade-up">
      <div className="flex items-center gap-3">
        {Icon && <span className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-brand-blue/30 to-brand-violet/30"><Icon className="h-5 w-5 text-blue-300" /></span>}
        <h1 className="h-page">{title}</h1>
      </div>
      {subtitle && <p className="muted mt-2 max-w-3xl">{subtitle}</p>}
    </div>
  );
}

export function Disclaimer({ children }) {
  return (
    <p className="flex gap-2 rounded-xl border border-white/10 bg-white/[0.03] p-3 text-xs leading-relaxed text-slate-400">
      <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-violet-300" />
      <span>{children || "TruthLens provides AI-generated misinformation risk assessments. Results are not definitive fact-checking conclusions. Always verify important claims using credible and independent sources."}</span>
    </p>
  );
}

export const fmtDate = (iso) => iso ? new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }) : "";

/** Never display 100% / 0% for a statistical model. */
export const fmtPct = (v) => (v >= 99.5 ? ">99%" : v < 0.5 ? "<1%" : `${Math.round(v)}%`);
