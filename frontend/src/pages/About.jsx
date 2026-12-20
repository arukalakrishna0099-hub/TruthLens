import { Cpu, Info } from "lucide-react";
import { Disclaimer, ErrorBox, PageHeader, Spinner } from "../components/ui";
import { useFetch } from "../hooks/useAsync";
import { api } from "../services/api";

const pct = (v) => `${(v * 100).toFixed(1)}%`;

function Confusion({ cm }) {
  const max = Math.max(...cm.flat());
  const cell = (v, good) => (
    <td className="p-1"><div className="grid h-20 place-items-center rounded-lg text-xl font-bold"
      style={{ background: `rgba(${good ? "52,211,153" : "248,113,113"},${0.15 + 0.6 * v / max})` }}>{v}</div></td>);
  return (
    <table className="mx-auto text-center text-xs text-slate-400" aria-label="Confusion matrix">
      <thead><tr><th></th><th className="pb-1">Predicted REAL</th><th className="pb-1">Predicted FAKE</th></tr></thead>
      <tbody><tr><th className="pr-2 text-right">Actual REAL</th>{cell(cm[0][0], true)}{cell(cm[0][1], false)}</tr>
        <tr><th className="pr-2 text-right">Actual FAKE</th>{cell(cm[1][0], false)}{cell(cm[1][1], true)}</tr></tbody></table>);
}

export default function About() {
  const { data: m, loading, error, reload } = useFetch(() => api.modelMetrics(), []);
  return (
    <div className="space-y-6">
      <PageHeader icon={Info} title="About TruthLens"
        subtitle="A third-year B.Tech Computer Science (Data Science) minor project: a working end-to-end NLP + machine learning application for misinformation risk assessment." />
      <div className="card text-sm leading-relaxed text-slate-300">
        <p>TruthLens turns text into TF-IDF features and classifies it with a model trained on labelled news articles. The trained model is saved once and reused for every prediction. Each result shows the model’s confidence, the words that influenced it, and recommendations for verifying the story.</p>
        <p className="mt-3"><b>Stack:</b> React · Tailwind · Recharts · FastAPI · scikit-learn · SQLAlchemy · PostgreSQL.</p>
      </div>
      <h2 className="flex items-center gap-2 text-xl font-bold"><Cpu className="h-5 w-5 text-violet-300" /> Model performance</h2>
      {loading ? <Spinner /> : error ? <ErrorBox message={error} onRetry={reload} /> : (<>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {[["Accuracy", m.test_metrics.accuracy], ["Precision", m.test_metrics.precision], ["Recall", m.test_metrics.recall], ["F1-score", m.test_metrics.f1_score], ["ROC-AUC", m.test_metrics.roc_auc]].map(([k, v]) =>
            <div key={k} className="card !p-4"><p className="muted">{k}</p><p className="mt-1 text-2xl font-extrabold">{k === "ROC-AUC" ? v.toFixed(3) : pct(v)}</p></div>)}
        </div>
        <p className="muted">Measured on a held-out test set of {m.test_metrics.n_samples} articles never used for training or model selection. Precision, recall and F1 are for the “fake” class.</p>
        <div className="grid gap-5 lg:grid-cols-2">
          <div className="card"><h3 className="mb-3 font-semibold">Confusion matrix</h3><Confusion cm={m.test_metrics.confusion_matrix} /></div>
          <div className="card"><h3 className="mb-3 font-semibold">Model comparison (validation set)</h3>
            <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="text-xs text-slate-500"><tr><th className="py-1">Model</th><th>Acc.</th><th>F1</th></tr></thead>
              <tbody>{m.validation_comparison.map((r) => <tr key={r.model} className={`border-t border-white/5 ${r.model === m.selected_model ? "font-semibold text-violet-300" : "text-slate-300"}`}>
                <td className="py-1.5">{r.model}{r.model === m.selected_model && " ✓"}</td><td>{pct(r.accuracy)}</td><td>{pct(r.f1_score)}</td></tr>)}</tbody></table></div>
            <p className="mt-3 text-xs text-slate-500">Selected: {m.selected_model} · {m.model_version} · {m.tfidf_features.toLocaleString()} TF-IDF features · split {m.split.train}/{m.split.validation}/{m.split.test}</p></div>
        </div>
        <div className="card"><h3 className="mb-2 font-semibold">Dataset & limitations</h3><p className="mb-2 text-sm text-slate-300">{m.dataset}. After removing missing, very short and duplicate records: {m.preprocessing.after_duplicates_removed} articles.</p>
          <ul className="list-inside list-disc space-y-1.5 text-sm text-slate-400">{m.limitations.map((l) => <li key={l}>{l}</li>)}</ul></div></>)}
      <Disclaimer />
    </div>
  );
}
