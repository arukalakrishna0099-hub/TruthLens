import { ArrowLeft } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import ResultReport from "../components/ResultReport";
import { ErrorBox, Spinner, fmtDate } from "../components/ui";
import { useFetch } from "../hooks/useAsync";
import { api } from "../services/api";

export default function HistoryDetail() {
  const { id } = useParams();
  const nav = useNavigate();
  const { data, loading, error, reload } = useFetch(() => api.getAnalysis(id), [id]);
  return (
    <div>
      <Link to="/history" className="mb-4 inline-flex items-center gap-1 text-sm text-slate-400 hover:text-white"><ArrowLeft className="h-4 w-4" /> Back to history</Link>
      {loading ? <Spinner /> : error ? (<div className="space-y-4"><ErrorBox message={error === "Analysis not found" ? "This analysis doesn’t exist or isn’t yours." : error} onRetry={reload} />
        <button className="btn-ghost" onClick={() => nav("/history")}>Back to history</button></div>) : (
        <div className="space-y-5">
          <div className="card"><p className="muted">{fmtDate(data.created_at)} · {data.category}</p>
            <h1 className="mt-1 text-xl font-bold sm:text-2xl">{data.headline}</h1>
            {data.article_text && <details className="mt-3"><summary className="cursor-pointer text-sm text-blue-300">Show analysed article text</summary>
              <p className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap rounded-lg bg-navy-900/60 p-3 text-sm text-slate-300">{data.article_text}</p></details>}</div>
          <ResultReport result={data} /></div>)}
    </div>
  );
}
