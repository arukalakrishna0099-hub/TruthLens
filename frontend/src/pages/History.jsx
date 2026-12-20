import { History as HistoryIcon, Search, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorBox, PageHeader, RiskBadge, Spinner, fmtDate, fmtPct } from "../components/ui";
import { useFetch } from "../hooks/useAsync";
import { api } from "../services/api";

export default function History() {
  const [search, setSearch] = useState("");
  const [q, setQ] = useState("");
  const [risk, setRisk] = useState("");
  const [page, setPage] = useState(1);
  const [confirmId, setConfirmId] = useState(null);
  const [delError, setDelError] = useState("");

  useEffect(() => { const t = setTimeout(() => { setQ(search); setPage(1); }, 300); return () => clearTimeout(t); }, [search]);
  const { data, loading, error, reload } = useFetch(() => api.history({ search: q, risk, page, page_size: 8 }), [q, risk, page]);

  const remove = async (id) => {
    setDelError("");
    try {
      await api.deleteAnalysis(id); setConfirmId(null);
      if (data.items.length === 1 && page > 1) setPage(page - 1); else reload();
    } catch (e) { setDelError(e.message); }
  };
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <div>
      <PageHeader icon={HistoryIcon} title="Analysis History" subtitle="Your previous analyses. Only you can see or delete them." />
      <div className="mb-5 flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1"><Search className="absolute left-3 top-3 h-4 w-4 text-slate-500" />
          <input className="input !pl-10" placeholder="Search headlines and article text…" value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search history" /></div>
        <select className="input sm:w-48" value={risk} onChange={(e) => { setRisk(e.target.value); setPage(1); }} aria-label="Filter by risk">
          <option value="">All risk levels</option><option>Low Risk</option><option>Medium Risk</option><option>High Risk</option></select>
      </div>
      <ErrorBox message={delError} />
      {loading && !data ? <Spinner /> : error ? <ErrorBox message={error} onRetry={reload} /> : !data.items.length ? (
        <EmptyState icon={HistoryIcon} title={q || risk ? "No matching analyses" : "No analyses yet"}>
          {q || risk ? "Try a different search or filter." : <>Analyse an article and it will appear here. <Link to="/analyzer" className="text-blue-300 underline">Go to the analyzer</Link></>}</EmptyState>
      ) : (
        <div className={`space-y-3 ${loading ? "opacity-60" : ""}`}>
          {data.items.map((a) => (
            <div key={a.analysis_id} className="card !p-4 transition hover:border-violet-400/30">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <Link to={`/history/${a.analysis_id}`} className="min-w-0 flex-1">
                  <p className="truncate font-semibold">{a.headline}</p>
                  <p className="muted mt-1">{fmtDate(a.created_at)} · {a.category} · confidence {fmtPct(a.confidence_score)}</p></Link>
                <div className="flex items-center gap-3"><RiskBadge level={a.risk_level} />
                  {confirmId === a.analysis_id ? (<span className="flex items-center gap-2 text-sm">Delete?
                    <button className="btn-danger !px-3 !py-1.5" onClick={() => remove(a.analysis_id)}>Yes</button>
                    <button className="btn-ghost !px-3 !py-1.5" onClick={() => setConfirmId(null)}>No</button></span>)
                    : <button className="rounded-lg p-2 text-slate-400 hover:bg-red-500/10 hover:text-red-300" aria-label={`Delete ${a.headline}`} onClick={() => setConfirmId(a.analysis_id)}><Trash2 className="h-4 w-4" /></button>}
                </div></div></div>))}
          <div className="flex items-center justify-between pt-2 text-sm text-slate-400">
            <span>{data.total} analyses</span>
            <div className="flex items-center gap-2"><button className="btn-ghost !py-1.5" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
              <span>Page {page} of {pages}</span>
              <button className="btn-ghost !py-1.5" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button></div></div>
        </div>)}
    </div>
  );
}
