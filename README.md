# TruthLens – AI-Powered Fake News & Misinformation Intelligence Platform

A full-stack Data Science project: a **trained TF-IDF machine-learning classifier** behind a **FastAPI** backend,
**PostgreSQL** storage and a **React** dashboard. It returns *AI-generated misinformation risk assessments* — it does
**not** claim to decide what is true.

## What is implemented

| Module | What it does | How |
|---|---|---|
| News Analyzer | Low / Medium / High risk, confidence, suspicious phrases, explanation, recommendations | Saved scikit-learn pipeline (`TF-IDF → Passive-Aggressive`, calibrated) |
| Explainable AI | Words that pushed the score up/down, style indicators, limitations | TF-IDF value × learned coefficient (exact for a linear model) |
| Headline Comparison | Similarity, headline terms missing from article, number/negation mismatches | TF-IDF cosine similarity |
| Claim Verification | Extracts main claim, matches reference DB, shows source/date/URL/score | TF-IDF cosine over `reference_sources` |
| Analytics Dashboard | Totals, risk split, daily/weekly trend, top suspicious phrases, per-category | Live SQL/Python aggregation of **your** records |
| History | Search, filter, open saved report, delete | PostgreSQL, per-user |
| Auth | Register / login / logout, bcrypt hashes, JWT | Every query is filtered by the signed-in user |

## Project structure
```
truthlens/
├── ml/                     preprocessing.py  train.py  predict.py  evaluation.py
│   ├── dataset/            fake_or_real_news.csv
│   └── saved_models/       truthlens_model.joblib  metrics.json  confusion_matrix.png
├── backend/                main.py  config.py  routes/ models/ schemas/ services/ database/ scripts/
├── frontend/src/           components/ pages/ services/ hooks/
├── tests/                  test_api.py (41 backend tests)   e2e/e2e.mjs (browser tests)
├── requirements.txt  .env.example  start.sh  .replit
```

## Honest notes (please read before your viva)
* **Dataset:** `fake_or_real_news.csv` (6,335 English articles, REAL/FAKE, mostly 2016 US politics). The spec suggests ISOT
  or WELFake, but Kaggle/Zenodo were unreachable from the build environment. To use one of them, put the CSV in
  `ml/dataset/`, adapt the column names in `ml/preprocessing.py` and run `python -m ml.train`. **Check the dataset's licence
  before publishing the project.**
* **Leakage fixed:** the first model keyed on web-scrape boilerplate ("share", "advertisement") and month/weekday names,
  which inflated accuracy. These tokens are removed (`ml/preprocessing.py`). Topic/time bias (e.g. "Hillary",
  "WikiLeaks") remains and is listed in the limitations shown in the app.
* **No BERT:** Hugging Face could not be downloaded in the build environment, so there is no transformer model and
  similarity is **lexical** (TF-IDF), not semantic. The code marks where to upgrade (`backend/services/nlp_similarity.py`).
* **Reference database:** 13 *sample/demo* records written by the author (no URLs, no dates – nothing is invented). They are
  labelled "Sample / demo record" in the UI. Add real, attributed records with
  `python -m backend.scripts.import_references your.csv`.
* **Confidence ≠ truth.** The UI says so everywhere, and shows ">99%" instead of "100%".
* Models trained on a small dataset are over-confident on unfamiliar text (other topics, satire, very short input).

## Model results (held-out test set, 931 articles, never used for training or model selection)
Accuracy **92.6%** · Precision **92.3%** · Recall **92.9%** · F1 **92.6%** · ROC-AUC **0.980**
Confusion matrix `[[431, 36], [33, 431]]` (rows = actual REAL/FAKE). Logistic Regression (C = 1, 10, 30) and
Passive-Aggressive (C = 0.01, 0.1, 1) were compared on a separate validation set; the best validation F1 was chosen.
Full numbers: `ml/saved_models/metrics.json` or the **About Project** page.

## Run locally
Requirements: Python 3.12, Node 20+, PostgreSQL 14+.
```bash
# 1. Database
createdb truthlens        # and a user, e.g.  CREATE USER truthlens WITH PASSWORD '...';
cp .env.example .env      # edit DATABASE_URL and JWT_SECRET
# 2. Backend + ML
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m ml.train        # optional: a trained model is already included
# 3. Frontend
cd frontend && npm install && npm run build && cd ..
# 4. Start (API + website on http://localhost:8000, interactive docs at /docs)
python -m uvicorn backend.main:app --reload
```
Frontend development with hot reload: `cd frontend && npm run dev` (proxies `/api` to port 8000).
Tables are created automatically on start-up and the sample references are seeded once.

## Deploy on Replit
1. Create a Repl from this folder; add a **PostgreSQL** database (provides `DATABASE_URL`).
2. In **Secrets** add `JWT_SECRET` (long random string). Never put secrets in frontend code.
3. Press **Run** – `start.sh` installs dependencies, builds the React app and serves everything on one port.
   If the `.joblib` model file is missing it trains one first (~15 s).

## Tests
```bash
createdb truthlens_test
DATABASE_URL=postgresql://user:pass@localhost/truthlens_test pytest -v      # 41 backend tests
```
Browser tests (`tests/e2e`) drive the real UI with headless Chrome: registration, analysis, comparison, claim check,
dashboard numbers vs database, history search/delete, **user-data isolation**, 375 px mobile layout on every page.

## API summary
`POST /api/auth/register|login` · `GET /api/auth/me` · `POST /api/analyze` · `GET /api/analysis/history?search=&risk=&page=`
· `GET|DELETE /api/analysis/{id}` · `POST /api/compare-headline` · `POST /api/verify-claim`
· `GET /api/analytics/overview|risk-distribution|trends|suspicious-phrases|category-breakdown`
· `GET /api/model/metrics|status` · `GET /api/health`. Protected routes need `Authorization: Bearer <token>`.

## Security notes and known gaps
* Passwords: bcrypt. Tokens: HS256 JWT (12 h). Logout is client-side (token discarded) – there is no server-side revocation.
* Other users' records return **404**, so IDs cannot be probed. Inputs are length-limited and validated; ORM queries are parameterised.
* The token is kept in `localStorage` (simple, but readable by any XSS). React escapes all user text.
* Not implemented: rate limiting, email verification, password reset, SHAP/LIME (TF-IDF coefficients are used instead).
