"""
Text preprocessing + dataset preparation for TruthLens.

IMPORTANT: `clean_text` is the single cleaning function used both when training
and when the API makes a prediction, so the model always sees text prepared
exactly the way it was trained.
"""
import html
import re
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

DATASET_PATH = Path(__file__).parent / "dataset" / "fake_or_real_news.csv"
LABEL_MAP = {"REAL": 0, "FAKE": 1}   # 1 = fake-news pattern
RANDOM_STATE = 42

# Tokens that identify the *source/crawl/time-period* of an article rather than how it is
# written. Inspecting the first model's top features showed it keying on web-page
# boilerplate ("share", "advertisement", "print") and publication dates
# ("october", weekday names) - shortcuts that inflate test scores but do not
# generalise. They are removed here, for training AND prediction.
_DATE_TOKENS = {
    "january", "february", "march", "april", "june", "july", "august", "september",
    "october", "november", "december", "jan", "feb", "mar", "apr", "jun", "jul", "aug",
    "sep", "sept", "oct", "nov", "dec", "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday", "mon", "tue", "tues", "wed", "thu", "thur", "thurs",
    "fri", "sat", "sun", "th", "st", "nd", "rd", "pm", "am", "est", "edt",
}
_BOILERPLATE_TOKENS = {
    "share", "shares", "print", "advertisement", "email", "comment", "comments",
    "article", "snip", "posted", "published", "photo", "video", "source", "com", "www",
    "tweet", "twitter", "facebook", "subscribe", "click", "read", "tagged", "tagging",
}
_DROP_TOKENS = _DATE_TOKENS | _BOILERPLATE_TOKENS

_TAG_RE = re.compile(r"<[^>]+>")
_URL_RE = re.compile(r"(https?://\S+|www\.\S+)")
_NON_ALPHA_RE = re.compile(r"[^a-z\s]")
_SPACE_RE = re.compile(r"\s+")


def clean_text(text: str) -> str:
    """Lower-case, strip HTML/URLs/special characters, collapse whitespace."""
    if not isinstance(text, str):
        return ""
    text = html.unescape(text)
    text = _TAG_RE.sub(" ", text)
    text = _URL_RE.sub(" ", text)
    text = text.lower()
    text = text.replace("\u2019", "'")
    text = re.sub(r"'s\b", "", text)          # possessives: "trump's" -> "trump"
    text = _NON_ALPHA_RE.sub(" ", text)
    tokens = [t for t in _SPACE_RE.split(text.strip()) if t and t not in _DROP_TOKENS]
    return " ".join(tokens)


def combine(headline: str, article: str) -> str:
    """Headline + article are modelled as one document (same as in training)."""
    return f"{headline or ''} {article or ''}".strip()


def load_and_prepare(path: Path = DATASET_PATH, min_words: int = 20):
    """Load CSV -> clean -> drop missing/short/duplicate rows. Returns (df, report)."""
    df = pd.read_csv(path)
    report = {"raw_rows": int(len(df))}

    df = df.dropna(subset=["text", "label"]).copy()
    df["title"] = df["title"].fillna("")
    report["after_missing_removed"] = int(len(df))

    df["label"] = df["label"].str.upper().str.strip()
    df = df[df["label"].isin(LABEL_MAP)]
    df["y"] = df["label"].map(LABEL_MAP)

    df["clean"] = [clean_text(combine(t, x)) for t, x in zip(df["title"], df["text"])]
    df = df[df["clean"].str.split().str.len() >= min_words]
    report["after_short_removed"] = int(len(df))

    # Duplicates are removed BEFORE splitting so the same article can never
    # appear in both train and test (prevents data leakage).
    df = df.drop_duplicates(subset="clean", keep="first")
    # Same text with conflicting labels is unusable noise: drop all copies.
    df = df[~df["clean"].duplicated(keep=False)]
    report["after_duplicates_removed"] = int(len(df))
    report["class_counts"] = {k: int((df["label"] == k).sum()) for k in LABEL_MAP}
    return df.reset_index(drop=True), report


def split_dataset(df: pd.DataFrame):
    """Stratified 70 / 15 / 15 train / validation / test split."""
    train, temp = train_test_split(
        df, test_size=0.30, stratify=df["y"], random_state=RANDOM_STATE)
    val, test = train_test_split(
        temp, test_size=0.50, stratify=temp["y"], random_state=RANDOM_STATE)
    return train.reset_index(drop=True), val.reset_index(drop=True), test.reset_index(drop=True)
