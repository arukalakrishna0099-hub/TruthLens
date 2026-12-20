"""
Lightweight NLP similarity for headline comparison and claim matching.

METHOD NOTE: Hugging Face sentence-embedding models could not be downloaded in the build
environment, so similarity here is TF-IDF cosine similarity (lexical, not semantic) -
"cars" vs "automobiles" will NOT match. It is honest, fast and runs on Replit. To upgrade, replace
`_cosine_pairs` with sentence-transformers embeddings; the API contract does not change.
Low similarity is NEVER treated as proof of misinformation.
"""
import re
import threading

import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.orm import ReferenceSource
from ml.predict import get_predictor
from ml.preprocessing import clean_text

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
_NEGATIONS = {"not", "no", "never", "denies", "denied", "false", "fake", "hoax", "without", "refuses", "cannot"}
_NUM_RE = re.compile(r"\d[\d,]*\.?\d*")


def split_sentences(text: str, min_words: int = 4) -> list[str]:
    return [s.strip() for s in _SENT_SPLIT.split(text) if len(s.split()) >= min_words]


def _content_terms(text: str) -> list[str]:
    return [t for t in clean_text(text).split() if len(t) > 2 and t not in ENGLISH_STOP_WORDS]


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "").rstrip(".") for n in _NUM_RE.findall(text)}


# ----------------------------------------------------------------------------
# Module 2: headline <-> article comparison
# ----------------------------------------------------------------------------
def compare_headline_article(headline: str, article: str) -> dict:
    vec = get_predictor().vectorizer            # reuse the TF-IDF fitted on the training corpus
    sentences = split_sentences(article) or [article]
    H = vec.transform([clean_text(headline)])
    A = vec.transform([clean_text(article)])
    S = vec.transform([clean_text(s) for s in sentences])

    doc_sim = float(cosine_similarity(H, A)[0, 0])
    sent_sims = cosine_similarity(H, S)[0]
    best_i = int(np.argmax(sent_sims))
    best_sim, best_sentence = float(sent_sims[best_i]), sentences[best_i]

    h_terms = list(dict.fromkeys(_content_terms(headline)))
    a_terms = set(_content_terms(article))
    missing = [t for t in h_terms if t not in a_terms]
    coverage = 1 - len(missing) / len(h_terms) if h_terms else 0.0

    # Topics the article is clearly about that the headline never mentions.
    row = A.tocoo()
    names = vec.get_feature_names_out()
    top_article = [names[j] for j in row.col[np.argsort(-row.data)] if " " not in names[j]][:12]
    not_in_headline = [t for t in top_article if t not in set(h_terms)][:6]

    flags = []
    h_nums, s_nums = _numbers(headline), _numbers(best_sentence)
    if h_nums and best_sim >= 0.10 and s_nums and not (h_nums & s_nums):
        flags.append(f"The headline mentions figure(s) {sorted(h_nums)} but the most closely matching "
                     f"article sentence contains different figure(s) {sorted(s_nums)}.")
    elif h_nums and not (h_nums <= _numbers(article)):
        flags.append(f"Figure(s) in the headline {sorted(h_nums - _numbers(article))} do not appear anywhere in the article.")
    h_neg = bool(_NEGATIONS & set(re.findall(r"[a-z']+", headline.lower())))
    s_neg = bool(_NEGATIONS & set(re.findall(r"[a-z']+", best_sentence.lower())))
    if best_sim >= 0.15 and h_neg != s_neg:
        flags.append("The headline and its most closely matching sentence differ in negation "
                     "(one contains a word like 'not'/'denies' and the other does not) - check whether the "
                     "headline reverses the article's meaning.")

    score = round(max(best_sim, doc_sim), 4)
    if score >= 0.30 and coverage >= 0.6:
        label = "Strong match"
    elif score >= 0.12 or coverage >= 0.5:
        label = "Partial match"
    else:
        label = "Weak match"

    parts = [f"{label}: the headline's wording overlaps with the article (similarity {score:.0%}, "
             f"{coverage:.0%} of its key terms appear in the article)."]
    if missing:
        parts.append("Headline terms not found in the article: " + ", ".join(missing[:8]) + ".")
    if flags:
        parts.append("Possible inconsistencies were flagged for you to review.")
    parts.append("This is a lexical comparison. A low score can simply mean the headline is paraphrased "
                 "and is not evidence of misinformation.")

    return {
        "similarity_score": score,
        "article_similarity": round(doc_sim, 4),
        "best_sentence_similarity": round(best_sim, 4),
        "best_matching_sentence": best_sentence[:400],
        "term_coverage": round(coverage, 4),
        "match_label": label,
        "missing_from_article": missing[:12],
        "article_topics_not_in_headline": not_in_headline,
        "potential_contradictions": flags,
        "explanation": " ".join(parts),
        "method": "TF-IDF cosine similarity (lexical), not semantic embeddings.",
    }


# ----------------------------------------------------------------------------
# Module 3: claim extraction + reference matching
# ----------------------------------------------------------------------------
def extract_main_claim(text: str) -> str:
    sents = split_sentences(text, min_words=3)
    if len(sents) <= 1:
        return text.strip()

    def score(s):
        words = s.split()
        caps = sum(1 for w in words[1:] if w[:1].isupper())
        s_score = len(_content_terms(s)) + 3 * len(_numbers(s)) + 2 * caps
        return s_score - (6 if s.endswith("?") else 0)
    return max(sents, key=score)


_ref_lock = threading.Lock()


class _RefIndex:
    key = None
    vec = None
    matrix = None
    rows = None


def _reference_index(db: Session):
    key = tuple(db.execute(select(func.count(ReferenceSource.source_id),
                                  func.max(ReferenceSource.source_id))).one())
    with _ref_lock:
      if _RefIndex.key != key:
          rows = db.scalars(select(ReferenceSource).order_by(ReferenceSource.source_id)).all()
          if not rows:
              _RefIndex.key, _RefIndex.rows, _RefIndex.vec, _RefIndex.matrix = key, [], None, None
          else:
              docs = [clean_text(f"{r.article_title} {r.article_content}") for r in rows]
              vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
              _RefIndex.matrix, _RefIndex.vec = vec.fit_transform(docs), vec
              _RefIndex.rows, _RefIndex.key = rows, key
    return _RefIndex


def verify_claim(db: Session, text: str, top_k: int = 3) -> dict:
    claim = extract_main_claim(text)
    idx = _reference_index(db)
    if not idx.rows:
        return {"extracted_claim": claim, "verification_status": "Could not be independently verified",
                "matches": [], "best_similarity": 0.0,
                "explanation": "The reference database is empty, so nothing could be compared.",
                "note": _NOTE}
    sims = cosine_similarity(idx.vec.transform([clean_text(claim)]), idx.matrix)[0]
    order = np.argsort(-sims)[:top_k]
    matches = []
    for i in order:
        if sims[i] <= 0:
            continue
        r = idx.rows[i]
        matches.append({
            "source_id": r.source_id, "source_name": r.source_name, "article_title": r.article_title,
            "article_url": r.article_url,                       # None when unavailable - never invented
            "publication_date": r.publication_date.isoformat() if r.publication_date else None,
            "source_category": r.source_category, "is_sample_record": bool(r.is_sample),
            "similarity_score": round(float(sims[i]), 4),
            "excerpt": r.article_content[:300],
        })
    best = matches[0]["similarity_score"] if matches else 0.0
    if best >= 0.35:
        status, msg = "Similar reference found", ("A reference record on a very similar topic was found. "
                                                   "Read it yourself to see whether it supports or contradicts the claim.")
    elif best >= 0.15:
        status, msg = "Partially related reference", "Only loosely related reference material was found."
    else:
        status, msg = "Could not be independently verified", ("No sufficiently similar record exists in the "
                                                              "reference database.")
        matches = [m for m in matches if m["similarity_score"] >= 0.05]
    return {"extracted_claim": claim, "verification_status": status, "matches": matches,
            "best_similarity": best, "explanation": msg, "note": _NOTE}


_NOTE = ("Similarity shows topical overlap with a reference record - it does NOT confirm or refute the claim. "
         "The reference database is small; absence of a match is not evidence that a claim is false.")
