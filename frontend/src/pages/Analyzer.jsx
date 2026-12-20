import { ScanSearch } from "lucide-react";
import { useState } from "react";
import ResultReport from "../components/ResultReport";
import { ErrorBox, PageHeader, Spinner } from "../components/ui";
import { useAction } from "../hooks/useAsync";
import { api } from "../services/api";

const CATEGORIES = ["Uncategorised", "Politics", "Health", "Science", "Business", "Technology", "Sports", "Entertainment", "World", "Other"];
// Clearly-labelled SAMPLE inputs so you can try the tool quickly. They are written for demonstration only.
const SAMPLES = {
  "Sensational sample": { headline: "SHOCKING!!! You won't believe what the elite are hiding from you",
    article_text: "BREAKING: Wake up sheeple! The mainstream media is covering up the truth about Hillary and the WikiLeaks emails. The elite do not want you to know this. Watch the video and share before it gets banned!!! This explosive bombshell exposes the whole corrupt system and the traitors behind it." },
  "Wire-style sample": { headline: "Senate committee schedules hearing on transportation funding bill",
    article_text: "WASHINGTON - A Senate committee said on Tuesday it will hold a hearing next week on a bill that would fund road and bridge repairs over five years, according to a statement from the committee chairman. Senator John Smith, a Republican, said the measure had support from both parties, while Democratic Senator Jane Doe said she wanted more details on how states would receive money. The Congressional Budget Office estimated the bill would cost about $50 billion, the senators said." },
};

export default function Analyzer() {
  const [f, setF] = useState({ headline: "", article_text: "", category: "Uncategorised" });
  const act = useAction(() => api.analyze(f));
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const tooShort = f.headline.trim().length < 5;

  return (
    <div>
      <PageHeader icon={ScanSearch} title="AI News Analyzer"
        subtitle="Paste a headline and the full article. The trained model returns a risk assessment with explanations. For reliable results, include the complete article text." />
      <form onSubmit={(e) => { e.preventDefault(); act.run(); }} className="card space-y-4">
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <span className="text-slate-500">Try a sample:</span>
          {Object.entries(SAMPLES).map(([k, v]) => <button key={k} type="button" className="chip border-white/15 text-slate-300 hover:bg-white/10" onClick={() => setF({ ...f, ...v })}>{k}</button>)}
        </div>
        <div><label className="label" htmlFor="headline">Headline</label>
          <input id="headline" className="input" value={f.headline} onChange={set("headline")} maxLength={500} required placeholder="Paste the news headline" /></div>
        <div><label className="label" htmlFor="article">Article text</label>
          <textarea id="article" className="input min-h-[200px] resize-y" value={f.article_text} onChange={set("article_text")} maxLength={50000} placeholder="Paste the complete news article…" />
          <p className="mt-1 text-right text-xs text-slate-500">{f.article_text.length.toLocaleString()} / 50,000</p></div>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div className="sm:w-56"><label className="label" htmlFor="cat">Category (optional)</label>
            <select id="cat" className="input" value={f.category} onChange={set("category")}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select></div>
          <button className="btn-primary" disabled={act.loading || tooShort}>{act.loading ? "Analysing…" : "Analyse article"}</button>
        </div>
        <ErrorBox message={act.error} />
      </form>
      <div className="mt-6">
        {act.loading && <Spinner label="Running the classifier…" />}
        {act.result && !act.loading && <ResultReport result={act.result} />}
      </div>
    </div>
  );
}
