"""
Prediction + explainability using the SAVED trained model (never retrains).

All risk scores come from `pipeline.predict_proba`. Explanations come from the
model's own learned coefficients x the article's TF-IDF values, so they describe
what really drove this prediction.
"""
import json
import re
from pathlib import Path

import joblib
import numpy as np

from ml.preprocessing import clean_text, combine

SAVED_DIR = Path(__file__).parent / "saved_models"
MODEL_PATH = SAVED_DIR / "truthlens_model.joblib"
METRICS_PATH = SAVED_DIR / "metrics.json"

# Risk bands on P(fake-news pattern). They are decision thresholds, not truth probabilities.
LOW_BELOW, HIGH_FROM = 0.35, 0.65

SENSATIONAL = {
    "shocking", "unbelievable", "outrage", "bombshell", "explosive", "exposed",
    "destroyed", "slams", "devastating", "horrifying", "terrifying", "stunning",
    "insane", "disgusting", "evil", "traitor", "cover-up", "coverup", "hoax",
    "conspiracy", "miracle", "secret", "banned", "censored", "wake up", "sheeple",
}
CLICKBAIT_PHRASES = [
    "you won't believe", "what happens next", "they don't want you to know",
    "the truth about", "share before", "mainstream media", "doctors hate",
    "going viral", "must watch", "breaking:", "wake up",
]


def pct_text(p: float) -> str:
    """Never present a statistical model as certain: show >99% / <1% instead of 100% / 0%."""
    if p >= 0.995:
        return ">99%"
    if p < 0.005:
        return "<1%"
    return f"{p:.0%}"


class ModelNotAvailable(RuntimeError):
    pass


class TruthLensPredictor:
    def __init__(self, model_path: Path = MODEL_PATH):
        if not model_path.exists():
            raise ModelNotAvailable(
                f"Trained model not found at {model_path}. Run `python -m ml.train` first.")
        bundle = joblib.load(model_path)
        self.pipeline = bundle["pipeline"]
        self.version = bundle["version"]
        self.model_name = bundle["model_name"]
        self.vectorizer = self.pipeline.named_steps["tfidf"]
        self.clf = self.pipeline.named_steps["clf"]
        self.feature_names = np.array(self.vectorizer.get_feature_names_out())
        self.coef = self._linear_coefficients()

    # ---- model internals --------------------------------------------------
    def _linear_coefficients(self) -> np.ndarray:
        """Coefficients toward the FAKE class (works for LogReg or calibrated PA)."""
        if hasattr(self.clf, "calibrated_classifiers_"):
            return np.mean([c.estimator.coef_[0] for c in self.clf.calibrated_classifiers_], axis=0)
        return self.clf.coef_[0]

    @staticmethod
    def risk_level(p_fake: float) -> str:
        if p_fake < LOW_BELOW:
            return "Low Risk"
        if p_fake >= HIGH_FROM:
            return "High Risk"
        return "Medium Risk"

    # ---- explainability ---------------------------------------------------
    def _term_contributions(self, cleaned: str, top_n: int = 8):
        x = self.vectorizer.transform([cleaned])
        idx = x.indices
        contrib = x.data * self.coef[idx]                 # tf-idf value x learned weight
        order = np.argsort(contrib)
        terms = [(self.feature_names[idx[i]], float(contrib[i])) for i in order]
        fake = [{"term": t, "weight": round(w, 4)} for t, w in terms[::-1] if w > 0][:top_n]
        real = [{"term": t, "weight": round(w, 4)} for t, w in terms if w < 0][:top_n]
        return fake, real

    @staticmethod
    def linguistic_indicators(raw: str) -> list:
        """Transparent, rule-based writing-style signals (NOT used by the classifier)."""
        words = re.findall(r"[A-Za-z']+", raw)
        n = max(len(words), 1)
        caps = [w for w in words if len(w) > 2 and w.isupper()]
        lower = raw.lower()
        sens = sorted({w for w in SENSATIONAL if w in lower})
        click = [p for p in CLICKBAIT_PHRASES if p in lower]
        excl = raw.count("!")
        return [
            {"name": "Exclamation marks", "value": excl, "flagged": excl >= 3,
             "detail": "Frequent exclamation marks are common in emotive writing."},
            {"name": "ALL-CAPS words", "value": f"{len(caps) / n:.1%}", "flagged": len(caps) / n > 0.05,
             "detail": "A high share of capitalised words can signal sensational tone."},
            {"name": "Sensational vocabulary", "value": ", ".join(sens) or "none", "flagged": len(sens) >= 2,
             "detail": "Emotionally charged words found in the text."},
            {"name": "Clickbait phrases", "value": ", ".join(click) or "none", "flagged": bool(click),
             "detail": "Phrases frequently used to provoke sharing."},
        ]

    # ---- main entry point -------------------------------------------------
    def predict(self, headline: str = "", article: str = "") -> dict:
        raw = combine(headline, article)
        cleaned = clean_text(raw)
        n_words = len(cleaned.split())
        if n_words == 0:
            raise ValueError("No analysable English words were found. TruthLens currently supports English-language text only.")

        proba = self.pipeline.predict_proba([cleaned])[0]    # [P(REAL), P(FAKE)]
        p_fake = float(proba[1])
        predicted = "FAKE" if p_fake >= 0.5 else "REAL"
        confidence = max(p_fake, 1 - p_fake)
        risk = self.risk_level(p_fake)

        fake_terms, real_terms = self._term_contributions(cleaned)
        ling = self.linguistic_indicators(raw)
        flagged = [i["name"] for i in ling if i["flagged"]]

        warnings = []
        if n_words < 50:
            warnings.append(
                "Very short input: the model was trained on full articles, so results for "
                "headlines or short snippets are much less reliable. Paste the full article.")
        if n_words > 0 and not fake_terms and not real_terms:
            warnings.append("Almost none of the words were known to the model; treat this result as unreliable.")

        return {
            "predicted_class": predicted,
            "risk_level": risk,
            "confidence_score": round(confidence * 100, 2),
            "fake_probability": round(p_fake * 100, 2),
            "model_version": self.version,
            # Only flag phrases as "suspicious" when the overall risk is not Low; in a low-risk
            # article the top fake-leaning terms are just ordinary words with a small weight.
            "suspicious_phrases": [t["term"] for t in fake_terms[:6]] if risk != "Low Risk" else [],
            "important_terms": {"misleading_leaning": fake_terms, "credible_leaning": real_terms},
            "linguistic_indicators": ling,
            "explanation": self._explain(risk, p_fake, confidence, fake_terms, real_terms, flagged),
            "recommendations": self._recommend(risk),
            "warnings": warnings,
            "word_count": n_words,
            "disclaimer": ("Confidence is the model's certainty in its own classification, not the "
                           "probability that the content is true or false. This is an AI-generated "
                           "risk assessment, not a fact-check."),
        }

    @staticmethod
    def _explain(risk, p_fake, confidence, fake_terms, real_terms, flagged) -> str:
        s = (f"The model estimates a {pct_text(p_fake)} likelihood that this text's wording matches the "
             f"patterns of articles labelled fake in its training data, giving a {risk.lower()} rating "
             f"(model confidence {pct_text(confidence)}).")
        if fake_terms:
            s += " Terms pushing toward a higher risk: " + ", ".join(t["term"] for t in fake_terms[:4]) + "."
        if real_terms:
            s += " Terms pushing toward lower risk: " + ", ".join(t["term"] for t in real_terms[:4]) + "."
        if flagged:
            s += " Style signals noticed: " + ", ".join(f.lower() for f in flagged) + "."
        return s + " This reflects writing patterns learned from data, not whether the claims are factually true."

    @staticmethod
    def _recommend(risk) -> list:
        recs = ["Check whether reputable, independent outlets report the same story.",
                "Look for the original source, author and publication date.",
                "Search the key claims on a fact-checking site before sharing."]
        if risk == "High Risk":
            recs.insert(0, "Treat this content with caution and avoid sharing it until verified.")
        elif risk == "Medium Risk":
            recs.insert(0, "The signal is mixed; verify important claims independently.")
        return recs


_predictor = None


def get_predictor() -> TruthLensPredictor:
    """Load the model once and reuse it for every request."""
    global _predictor
    if _predictor is None:
        _predictor = TruthLensPredictor()
    return _predictor


def load_metrics() -> dict:
    if not METRICS_PATH.exists():
        raise ModelNotAvailable("metrics.json not found. Run `python -m ml.train` first.")
    return json.loads(METRICS_PATH.read_text())
