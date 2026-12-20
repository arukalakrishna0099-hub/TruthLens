import { ExternalLink, FileSearch } from "lucide-react";
import { useState } from "react";
import { Disclaimer, ErrorBox, Meter, PageHeader, Spinner } from "../components/ui";
import { useAction } from "../hooks/useAsync";
import { api } from "../services/api";

const STATUS_STYLE = {
  "Similar reference found": "border-emerald-400/40 bg-emerald-500/15 text-emerald-300",
  "Partially related reference": "border-amber-400/40 bg-amber-500/15 text-amber-300",
  "Could not be independently verified": "border-slate-400/40 bg-slate-500/15 text-slate-300",
};

export default function SourceVerify() {
  const [claim, setClaim] = useState("");
  const act = useAction(() => api.verifyClaim({ claim }));
  const r = act.result;
  return (
    <div>
      <PageHeader icon={FileSearch} title="Claim Similarity & Source Verification"
        subtitle="Submit a claim or short passage. TruthLens extracts the main claim and compares it with its reference database. Similarity shows topical overlap — it does not confirm or refute a claim." />
      <form onSubmit={(e) => { e.preventDefault(); act.run(); }} className="card space-y-4">
        <div><label className="label" htmlFor="claim">Claim or statement</label>
          <textarea id="claim" className="input min-h-[120px]" value={claim} onChange={(e) => setClaim(e.target.value)} maxLength={3000} required placeholder="e.g. The Great Wall of China is visible from the Moon" /></div>
        <ErrorBox message={act.error} />
        <button className="btn-primary" disabled={act.loading || claim.trim().length < 10}>{act.loading ? "Searching…" : "Check claim"}</button>
      </form>
      {act.loading && <Spinner label="Searching reference database…" />}
      {r && !act.loading && (
        <div className="mt-6 space-y-5 animate-fade-up">
          <div className="card">
            <span className={`chip !px-4 !py-1.5 !text-sm !font-bold ${STATUS_STYLE[r.verification_status]}`}>{r.verification_status}</span>
            <p className="mt-3 text-sm text-slate-300">{r.explanation}</p>
            <p className="mt-3 text-xs uppercase tracking-wide text-slate-500">Extracted main claim</p>
            <p className="rounded-lg bg-navy-900/60 p-3 text-sm italic">“{r.extracted_claim}”</p>
          </div>
          {r.matches.map((m) => (
            <div key={m.source_id} className="card">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div><h4 className="font-semibold">{m.article_title}</h4>
                  <p className="muted">{m.source_name} · {m.source_category}</p></div>
                {m.is_sample_record && <span className="chip border-violet-400/30 bg-violet-500/10 text-violet-300">Sample / demo record</span>}</div>
              <p className="mt-3 text-sm text-slate-300">{m.excerpt}</p>
              <div className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
                <div><span className="text-slate-500">Published:</span> {m.publication_date || "Date not available"}</div>
                <div className="sm:col-span-2"><span className="text-slate-500">URL:</span> {m.article_url
                  ? <a href={m.article_url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-blue-300 hover:underline">{m.article_url}<ExternalLink className="h-3 w-3" /></a>
                  : "Not available"}</div></div>
              <div className="mt-3"><div className="mb-1 flex justify-between text-xs text-slate-400"><span>Similarity</span><b>{(m.similarity_score * 100).toFixed(0)}%</b></div>
                <Meter value={m.similarity_score * 100} color="#3b82f6" label="Similarity" /></div>
            </div>))}
          <Disclaimer>{r.note}</Disclaimer>
        </div>)}
    </div>
  );
}
