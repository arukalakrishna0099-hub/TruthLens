import { AlertTriangle, BarChart3, CheckCircle2, Lightbulb, Sparkles } from "lucide-react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Disclaimer, Meter, RISK_COLOR, RiskBadge, fmtPct } from "./ui";

/** Full explainable report. Used by the Analyzer (fresh result) and History (saved report). */
export default function ResultReport({ result }) {
  const r = result.result_json || result;
  const risk = r.risk_level;
  const terms = [
    ...(r.important_terms?.misleading_leaning || []).map((t) => ({ term: t.term, weight: t.weight })),
    ...(r.important_terms?.credible_leaning || []).map((t) => ({ term: t.term, weight: t.weight })),
  ].sort((a, b) => b.weight - a.weight);

  return (
    <div className="space-y-5 animate-fade-up">
      <div className="card">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="muted">Misinformation risk assessment</p>
            <div className="mt-1 flex items-center gap-3"><RiskBadge level={risk} big />
              <span className="text-sm text-slate-400">Model label: <b className="text-slate-200">{r.predicted_class === "FAKE" ? "Fake-news pattern" : "Credible-news pattern"}</b></span></div>
          </div>
          <span className="text-xs text-slate-500">Model {r.model_version}</span>
        </div>
        <div className="mt-5 grid gap-5 sm:grid-cols-2">
          <div>
            <div className="mb-1.5 flex justify-between text-sm"><span>Model confidence</span><b>{fmtPct(r.confidence_score)}</b></div>
            <Meter value={r.confidence_score} color="#8b5cf6" label="Model confidence" />
            <p className="mt-1.5 text-xs text-slate-500">How certain the model is of its own classification. <b>Not</b> the probability the content is true.</p>
          </div>
          <div>
            <div className="mb-1.5 flex justify-between text-sm"><span>Similarity to fake-news patterns</span><b>{fmtPct(r.fake_probability)}</b></div>
            <Meter value={r.fake_probability} color={RISK_COLOR[risk]} label="Fake pattern likelihood" />
            <p className="mt-1.5 text-xs text-slate-500">Risk bands: Low &lt; 35% · Medium 35–65% · High ≥ 65%.</p>
          </div>
        </div>
      </div>

      {!!r.warnings?.length && r.warnings.map((w) => (
        <div key={w} className="flex gap-3 rounded-xl border border-amber-400/30 bg-amber-500/10 p-4 text-sm text-amber-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /> {w}</div>))}

      <div className="card">
        <h3 className="mb-2 flex items-center gap-2 font-semibold"><Sparkles className="h-4 w-4 text-violet-300" /> AI explanation</h3>
        <p className="text-sm leading-relaxed text-slate-300">{r.explanation}</p>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="card">
          <h3 className="mb-3 flex items-center gap-2 font-semibold"><AlertTriangle className="h-4 w-4 text-red-300" /> Suspicious phrases</h3>
          {r.suspicious_phrases?.length ? (
            <div className="flex flex-wrap gap-2">{r.suspicious_phrases.map((p) =>
              <span key={p} className="chip border-red-400/30 bg-red-500/10 text-red-200">{p}</span>)}</div>
          ) : <p className="muted">No terms strongly associated with fake-news patterns were found.</p>}
          <h4 className="mb-2 mt-5 text-sm font-semibold text-slate-300">Writing-style indicators</h4>
          <ul className="space-y-2">{r.linguistic_indicators?.map((i) => (
            <li key={i.name} className="flex items-start gap-2 text-sm">
              {i.flagged ? <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" /> : <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />}
              <span><b>{i.name}:</b> <span className="text-slate-300">{String(i.value)}</span>
                <span className="block text-xs text-slate-500">{i.detail}</span></span>
            </li>))}</ul>
          <p className="mt-3 text-xs text-slate-500">Style indicators are simple rules shown for transparency; they are not part of the model’s score.</p>
        </div>

        <div className="card">
          <h3 className="mb-1 flex items-center gap-2 font-semibold"><BarChart3 className="h-4 w-4 text-blue-300" /> What influenced the model</h3>
          <p className="mb-3 text-xs text-slate-500">TF-IDF term weight × learned model coefficient. Red pushes toward higher risk, green toward lower.</p>
          {terms.length ? (
            <ResponsiveContainer width="100%" height={Math.max(160, terms.length * 26)}>
              <BarChart data={terms} layout="vertical" margin={{ left: 8, right: 16 }}>
                <XAxis type="number" hide />
                <YAxis type="category" dataKey="term" width={110} tick={{ fill: "#cbd5e1", fontSize: 12 }} axisLine={false} tickLine={false} />
                <Tooltip isAnimationActive={false} cursor={{ fill: "rgba(255,255,255,.05)" }} contentStyle={{ background: "#121a33", border: "1px solid rgba(255,255,255,.1)", borderRadius: 12 }}
                  formatter={(v) => [v.toFixed(3), "influence"]} />
                <Bar dataKey="weight" radius={4} isAnimationActive={false}>{terms.map((t) => <Cell key={t.term} fill={t.weight > 0 ? "#f87171" : "#34d399"} />)}</Bar>
              </BarChart>
            </ResponsiveContainer>
          ) : <p className="muted">Too few recognisable terms to explain this result.</p>}
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="card">
          <h3 className="mb-3 flex items-center gap-2 font-semibold"><Lightbulb className="h-4 w-4 text-amber-300" /> How to verify further</h3>
          <ul className="list-inside list-disc space-y-1.5 text-sm text-slate-300">{r.recommendations?.map((x) => <li key={x}>{x}</li>)}</ul>
        </div>
        <div className="card">
          <h3 className="mb-3 font-semibold">Model limitations</h3>
          <ul className="list-inside list-disc space-y-1.5 text-sm text-slate-400">{r.model_limitations?.map((x) => <li key={x}>{x}</li>)}</ul>
        </div>
      </div>
      <Disclaimer>{r.disclaimer}</Disclaimer>
    </div>
  );
}
