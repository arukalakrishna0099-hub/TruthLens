import { BarChart3, Brain, FileSearch, GitCompare, ScanSearch, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { Disclaimer } from "../components/ui";

const FEATURES = [
  [Brain, "AI News Detection", "A TF-IDF machine-learning classifier trained on labelled news articles scores misinformation risk."],
  [GitCompare, "Headline Comparison", "Checks how well a headline is supported by the article text it claims to summarise."],
  [FileSearch, "Claim Verification", "Matches a claim against a reference database and shows source, date and similarity."],
  [ShieldCheck, "Explainable AI", "See which words and writing patterns influenced each prediction."],
  [BarChart3, "News Trend Analytics", "Live dashboards computed from your saved analyses."],
];
const STEPS = ["Submit a news article", "AI analyses the content", "Model identifies misinformation risk indicators", "Receive an explainable analysis report"];

export default function Home() {
  return (
    <div className="space-y-16 pt-6 sm:pt-12">
      <section className="mx-auto max-w-3xl text-center animate-fade-up">
        <span className="chip mb-5 border-violet-400/30 bg-violet-500/10 text-violet-300">AI-powered misinformation intelligence</span>
        <h1 className="text-4xl font-extrabold leading-tight tracking-tight sm:text-6xl">
          Question Everything. <span className="bg-gradient-to-r from-brand-blue to-brand-violet bg-clip-text text-transparent">Verify Before You Share.</span>
        </h1>
        <p className="mx-auto mt-5 max-w-2xl text-slate-400 sm:text-lg">
          An AI-powered intelligence platform designed to analyse news content, identify misinformation indicators and help you make informed decisions.
        </p>
        <div className="mt-8 flex flex-col justify-center gap-3 sm:flex-row">
          <Link to="/analyzer" className="btn-primary !px-7 !py-3"><ScanSearch className="h-4 w-4" /> Analyse News</Link>
          <Link to="/dashboard" className="btn-ghost !px-7 !py-3">Explore Dashboard</Link>
        </div>
      </section>

      <section>
        <h2 className="mb-6 text-center text-2xl font-bold">Everything you need to assess a story</h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(([Icon, title, text]) => (
            <div key={title} className="card transition hover:-translate-y-1 hover:border-violet-400/30">
              <span className="mb-3 grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-brand-blue/30 to-brand-violet/30"><Icon className="h-5 w-5 text-blue-300" /></span>
              <h3 className="font-semibold">{title}</h3><p className="muted mt-1">{text}</p>
            </div>))}
        </div>
      </section>

      <section>
        <h2 className="mb-6 text-center text-2xl font-bold">How it works</h2>
        <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {STEPS.map((s, i) => (
            <li key={s} className="card relative">
              <span className="mb-3 grid h-9 w-9 place-items-center rounded-full bg-gradient-to-br from-brand-blue to-brand-violet text-sm font-bold">{i + 1}</span>
              <p className="font-medium">{s}</p>
            </li>))}
        </ol>
      </section>
      <section className="mx-auto max-w-3xl"><Disclaimer /></section>
    </div>
  );
}
