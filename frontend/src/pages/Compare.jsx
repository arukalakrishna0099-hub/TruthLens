import { AlertTriangle, GitCompare } from "lucide-react";
import { useState } from "react";
import { Disclaimer, ErrorBox, Meter, PageHeader, Spinner } from "../components/ui";
import { useAction } from "../hooks/useAsync";
import { api } from "../services/api";

const LABEL_COLOR = { "Strong match": "#34d399", "Partial match": "#fbbf24", "Weak match": "#f87171" };

export default function Compare() {
  const [f, setF] = useState({ headline: "", article_text: "" });
  const act = useAction(() => api.compare(f));
  const r = act.result;
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const Chips = ({ items, cls }) => items?.length
    ? <div className="flex flex-wrap gap-2">{items.map((t) => <span key={t} className={`chip ${cls}`}>{t}</span>)}</div> : <p className="muted">None found.</p>;

  return (
    <div>
      <PageHeader icon={GitCompare} title="Headline & Article Comparison"
        subtitle="Checks how closely a headline matches its article, which headline terms the article never mentions, and possible inconsistencies. A low score alone does not mean misinformation." />
      <form onSubmit={(e) => { e.preventDefault(); act.run(); }} className="card space-y-4">
        <div><label className="label" htmlFor="h">Headline</label>
          <input id="h" className="input" value={f.headline} onChange={set("headline")} maxLength={500} required /></div>
        <div><label className="label" htmlFor="a">Article text</label>
          <textarea id="a" className="input min-h-[180px]" value={f.article_text} onChange={set("article_text")} maxLength={50000} required minLength={30} /></div>
        <ErrorBox message={act.error} />
        <button className="btn-primary" disabled={act.loading || f.headline.trim().length < 5 || f.article_text.trim().length < 30}>{act.loading ? "Comparing…" : "Compare"}</button>
      </form>
      {act.loading && <Spinner label="Comparing headline and article…" />}
      {r && !act.loading && (
        <div className="mt-6 space-y-5 animate-fade-up">
          <div className="card">
            <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="text-lg font-bold" style={{ color: LABEL_COLOR[r.match_label] }}>{r.match_label}</h3>
              <span className="text-2xl font-extrabold">{(r.similarity_score * 100).toFixed(0)}%<span className="ml-1 text-sm font-normal text-slate-400">similarity</span></span></div>
            <div className="mt-3"><Meter value={r.similarity_score * 100} color={LABEL_COLOR[r.match_label]} label="Similarity" /></div>
            <p className="mt-4 text-sm leading-relaxed text-slate-300">{r.explanation}</p>
            <p className="mt-2 text-xs text-slate-500">Headline terms found in article: {(r.term_coverage * 100).toFixed(0)}% · Method: {r.method}</p>
          </div>
          <div className="grid gap-5 lg:grid-cols-2">
            <div className="card"><h4 className="mb-2 font-semibold">Most closely matching article sentence</h4>
              <p className="rounded-lg bg-navy-900/60 p-3 text-sm italic text-slate-300">“{r.best_matching_sentence}”</p></div>
            <div className="card"><h4 className="mb-2 font-semibold">Headline terms missing from the article</h4>
              <Chips items={r.missing_from_article} cls="border-amber-400/30 bg-amber-500/10 text-amber-200" /></div>
            <div className="card"><h4 className="mb-2 font-semibold">Article topics the headline doesn’t mention</h4>
              <Chips items={r.article_topics_not_in_headline} cls="border-blue-400/30 bg-blue-500/10 text-blue-200" /></div>
            <div className="card"><h4 className="mb-2 flex items-center gap-2 font-semibold"><AlertTriangle className="h-4 w-4 text-amber-300" /> Potential inconsistencies</h4>
              {r.potential_contradictions.length ? <ul className="list-inside list-disc space-y-2 text-sm text-amber-100">{r.potential_contradictions.map((c) => <li key={c}>{c}</li>)}</ul>
                : <p className="muted">No numeric or negation mismatches detected.</p>}</div>
          </div>
          <Disclaimer />
        </div>)}
    </div>
  );
}
