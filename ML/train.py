"""
Train the TruthLens classifier.

    python -m ml.train

Steps: load + clean data -> dedupe -> stratified train/val/test split ->
fit TF-IDF on TRAIN ONLY -> tune/compare Logistic Regression and Passive
Aggressive on the VALIDATION set -> evaluate the chosen model ONCE on the
untouched TEST set -> save pipeline + metrics + confusion-matrix image.
"""
import json
import time
from datetime import date
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.pipeline import Pipeline

from ml.evaluation import evaluate, plot_confusion_matrix
from ml.preprocessing import RANDOM_STATE, load_and_prepare, split_dataset

OUT_DIR = Path(__file__).parent / "saved_models"
OUT_DIR.mkdir(exist_ok=True)


def make_vectorizer():
    return TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=3,
                           max_df=0.9, max_features=100_000, sublinear_tf=True)


def candidates():
    for c in (1, 10, 30):
        yield f"LogisticRegression(C={c})", "logistic_regression", LogisticRegression(
            C=c, max_iter=2000, random_state=RANDOM_STATE)
    for c in (0.01, 0.1, 1.0):
        # Passive-Aggressive (PA-I) classifier. sklearn deprecated the dedicated
        # PassiveAggressiveClassifier class; this SGDClassifier configuration is the
        # officially recommended exact equivalent. It has no predict_proba, so it is
        # calibrated (sigmoid) to obtain usable probabilities.
        yield f"PassiveAggressive(C={c})", "passive_aggressive", CalibratedClassifierCV(
            SGDClassifier(loss="hinge", penalty=None, learning_rate="pa1", eta0=c,
                          max_iter=1000, random_state=RANDOM_STATE),
            cv=3, method="sigmoid")


def main():
    t0 = time.time()
    df, prep_report = load_and_prepare()
    train, val, test = split_dataset(df)
    print("Prepared:", prep_report)
    print(f"Split sizes  train={len(train)} val={len(val)} test={len(test)}")

    vec = make_vectorizer()
    Xtr = vec.fit_transform(train["clean"])        # fitted on TRAIN only
    Xva, Xte = vec.transform(val["clean"]), vec.transform(test["clean"])
    print("TF-IDF features:", Xtr.shape[1])

    results, best = [], None
    for name, family, clf in candidates():
        clf.fit(Xtr, train["y"])
        score = clf.predict_proba(Xva)[:, 1]
        m = evaluate(val["y"], clf.predict(Xva), score)
        results.append({"model": name, "family": family, **{k: m[k] for k in
                        ("accuracy", "precision", "recall", "f1_score", "roc_auc")}})
        print(f"  val  {name:32s} acc={m['accuracy']:.4f} f1={m['f1_score']:.4f}")
        if best is None or m["f1_score"] > best[0]:
            best = (m["f1_score"], name, family, clf)

    _, best_name, best_family, best_clf = best
    print("Selected on validation F1:", best_name)

    # ---- one-time evaluation on the untouched test set -----------------------
    test_pred = best_clf.predict(Xte)
    test_metrics = evaluate(test["y"], test_pred, best_clf.predict_proba(Xte)[:, 1])
    print("TEST:", {k: v for k, v in test_metrics.items() if k != "confusion_matrix"})
    print("Confusion matrix [[TN FP],[FN TP]]:", test_metrics["confusion_matrix"])

    version = f"tfidf-{best_family.replace('_', '')}-v1-{date.today():%Y%m%d}"
    pipeline = Pipeline([("tfidf", vec), ("clf", best_clf)])
    joblib.dump({"pipeline": pipeline, "version": version, "model_name": best_name},
                OUT_DIR / "truthlens_model.joblib", compress=3)

    metrics = {
        "model_version": version,
        "selected_model": best_name,
        "algorithm_family": best_family,
        "trained_on": str(date.today()),
        "dataset": "fake_or_real_news.csv (6,335 labelled news articles, REAL/FAKE)",
        "preprocessing": prep_report,
        "split": {"train": len(train), "validation": len(val), "test": len(test)},
        "tfidf_features": int(Xtr.shape[1]),
        "validation_comparison": results,
        "test_metrics": test_metrics,
        "training_seconds": round(time.time() - t0, 1),
        "limitations": [
            "Trained on a single English-language, mostly US-politics dataset (c. 2016); "
            "it may not generalise to other topics, languages or time periods.",
            "The model learns writing-style and vocabulary patterns of its training sources, "
            "not factual truth. Output is a risk assessment, not a fact-check.",
            "Test-set scores are likely optimistic compared with real-world news.",
            "Linear models trained on a few thousand articles tend to be over-confident on unfamiliar "
            "text (satire, other topics, very short input); treat very high scores with caution.",
        ],
    }
    (OUT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))
    plot_confusion_matrix(test_metrics["confusion_matrix"], OUT_DIR / "confusion_matrix.png")
    print(f"Saved model + metrics to {OUT_DIR}  ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
