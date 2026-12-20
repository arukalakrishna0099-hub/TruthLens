import { Activity, BarChart3, ScanSearch } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { EmptyState, ErrorBox, PageHeader, RISK_COLOR, Spinner, fmtDate } from "../components/ui";
import { useFetch } from "../hooks/useAsync";
import { api } from "../services/api";

const TIP = { contentStyle: { background: "#121a33", border: "1px solid rgba(255,255,255,.1)", borderRadius: 12 } };
const LEG = { wrapperStyle: { fontSize: 12, color: "#94a3b8" }, iconSize: 10 };
const AX = { tick: { fill: "#94a3b8", fontSize: 12 }, axisLine: false, tickLine: false };

function Stat({ label, value, color }) {
  return <div className="card !p-4"><p className="muted">{label}</p><p className="mt-1 text-3xl font-extrabold" style={{ color }}>{value}</p></div>;
}

export default function Dashboard() {
  const [period, setPeriod] = useState("daily");
  const all = useFetch(() => Promise.all([api.overview(), api.riskDistribution(), api.phrases(), api.categories()]), []);
  const trend = useFetch(() => api.trends(period, period === "daily" ? 30 : 90), [period]);

  if (all.loading) return <Spinner label="Loading analytics…" />;
  if (all.error) return <ErrorBox message={all.error} onRetry={all.reload} />;
  const [ov, dist, phrases, cats] = all.data;

  if (!ov.total_analyses) return (<div><PageHeader icon={BarChart3} title="Analytics Dashboard" />
    <EmptyState icon={Activity} title="No analyses yet">Your dashboard is calculated from your saved analyses. Analyse an article to see charts here.
      <div className="mt-4"><Link to="/analyzer" className="btn-primary"><ScanSearch className="h-4 w-4" /> Analyse News</Link></div></EmptyState></div>);

  const pie = dist.filter((d) => d.count > 0);
  return (
    <div>
      <PageHeader icon={BarChart3} title="Analytics Dashboard" subtitle={`Calculated live from your saved analyses${ov.last_analysis_at ? ` · last analysis ${fmtDate(ov.last_analysis_at)}` : ""}.`} />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label="Total articles analysed" value={ov.total_analyses} />
        <Stat label="Low risk" value={ov.low_risk} color={RISK_COLOR["Low Risk"]} />
        <Stat label="Medium risk" value={ov.medium_risk} color={RISK_COLOR["Medium Risk"]} />
        <Stat label="High risk" value={ov.high_risk} color={RISK_COLOR["High Risk"]} />
      </div>
      <div className="mt-5 grid gap-5 lg:grid-cols-5">
        <div className="card lg:col-span-2"><h3 className="mb-2 font-semibold">Risk distribution</h3>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart><Pie data={pie} dataKey="count" nameKey="risk_level" innerRadius={55} outerRadius={90} paddingAngle={3} stroke="none" isAnimationActive={false}>{pie.map((d) => <Cell key={d.risk_level} fill={RISK_COLOR[d.risk_level]} />)}</Pie>
              <Tooltip {...TIP} formatter={(v, n, e) => [`${v} (${e.payload.percentage}%)`, n]} /><Legend {...LEG} /></PieChart></ResponsiveContainer></div>
        <div className="card lg:col-span-3">
          <div className="mb-2 flex items-center justify-between"><h3 className="font-semibold">Analysis trend</h3>
            <div className="flex rounded-lg bg-navy-900 p-0.5 text-xs">{["daily", "weekly"].map((p) =>
              <button key={p} onClick={() => setPeriod(p)} className={`rounded-md px-3 py-1 capitalize ${period === p ? "bg-white/10" : "text-slate-400"}`}>{p}</button>)}</div></div>
          {trend.loading ? <Spinner /> : trend.error ? <ErrorBox message={trend.error} onRetry={trend.reload} /> : (
            <ResponsiveContainer width="100%" height={250}>
              <LineChart data={trend.data} margin={{ left: -20, right: 8 }}><CartesianGrid stroke="rgba(255,255,255,.06)" vertical={false} />
                <XAxis dataKey="date" {...AX} tickFormatter={(d) => d.slice(5)} /><YAxis allowDecimals={false} {...AX} /><Tooltip {...TIP} /><Legend {...LEG} />
                <Line isAnimationActive={false} type="monotone" dataKey="total" name="Total" stroke="#8b5cf6" strokeWidth={2.5} dot={false} />
                <Line isAnimationActive={false} type="monotone" dataKey="high" name="High" stroke={RISK_COLOR["High Risk"]} strokeWidth={2} dot={false} />
                <Line isAnimationActive={false} type="monotone" dataKey="low" name="Low" stroke={RISK_COLOR["Low Risk"]} strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer>)}</div>
      </div>
      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <div className="card"><h3 className="mb-2 font-semibold">Most frequently detected suspicious expressions</h3>
          {phrases.length ? (<ResponsiveContainer width="100%" height={Math.max(180, phrases.length * 30)}>
            <BarChart data={phrases} layout="vertical" margin={{ left: 10 }}><XAxis type="number" allowDecimals={false} {...AX} />
              <YAxis type="category" dataKey="phrase" width={110} {...AX} tick={{ fill: "#cbd5e1", fontSize: 12 }} /><Tooltip {...TIP} cursor={{ fill: "rgba(255,255,255,.05)" }} />
              <Bar isAnimationActive={false} dataKey="count" name="Analyses" fill="#3b82f6" radius={4} /></BarChart></ResponsiveContainer>)
            : <p className="muted">No suspicious expressions detected yet.</p>}</div>
        <div className="card"><h3 className="mb-2 font-semibold">Category-wise risk patterns</h3>
          <ResponsiveContainer width="100%" height={Math.max(220, cats.length * 44)}>
            <BarChart data={cats} margin={{ left: -20 }}><CartesianGrid stroke="rgba(255,255,255,.06)" vertical={false} />
              <XAxis dataKey="category" {...AX} /><YAxis allowDecimals={false} {...AX} /><Tooltip {...TIP} cursor={{ fill: "rgba(255,255,255,.05)" }} /><Legend {...LEG} />
              <Bar isAnimationActive={false} dataKey="low" name="Low" stackId="a" fill={RISK_COLOR["Low Risk"]} /><Bar isAnimationActive={false} dataKey="medium" name="Medium" stackId="a" fill={RISK_COLOR["Medium Risk"]} />
              <Bar isAnimationActive={false} dataKey="high" name="High" stackId="a" fill={RISK_COLOR["High Risk"]} radius={[4, 4, 0, 0]} /></BarChart></ResponsiveContainer></div>
      </div>
      <div className="mt-5 grid grid-cols-2 gap-4 lg:grid-cols-3">
        <Stat label="Average model confidence" value={`${ov.average_confidence}%`} />
        <Stat label="Headline comparisons" value={ov.headline_comparisons} />
        <Stat label="Claim verifications" value={ov.claim_verifications} />
      </div>
    </div>
  );
}
