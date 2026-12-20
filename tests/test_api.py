"""End-to-end API tests: real PostgreSQL, real trained model. Run:  pytest -v"""
import pytest

from ml.predict import get_predictor
from tests.conftest import SENSATIONAL, WIRE_STYLE, make_user


# ------------------------------------------------------------------ health / model
def test_health_and_model_status(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    s = client.get("/api/model/status").json()
    assert s["loaded"] is True and s["vocabulary_size"] > 1000 and 0.8 < s["test_accuracy"] <= 1


def test_model_metrics_complete(client):
    m = client.get("/api/model/metrics").json()
    t = m["test_metrics"]
    for k in ("accuracy", "precision", "recall", "f1_score", "confusion_matrix"):
        assert k in t
    assert sum(map(sum, t["confusion_matrix"])) == t["n_samples"]
    assert m["split"]["test"] == t["n_samples"]


# ------------------------------------------------------------------ authentication
def test_register_login_flow(client):
    _, u = make_user(client)
    r = client.post("/api/auth/login", json={"email": u["email"], "password": "S3cure-pass!"})
    assert r.status_code == 200 and r.json()["user"]["email"] == u["email"]
    assert "password_hash" not in r.text and "S3cure-pass" not in r.text   # no secrets leak in responses


def test_register_rejects_bad_input(client):
    assert client.post("/api/auth/register", json={"name": "A", "email": "nope", "password": "S3cure-pass!"}).status_code == 422
    assert client.post("/api/auth/register", json={"name": "A", "email": "a@b.com", "password": "short"}).status_code == 422


def test_duplicate_email_and_case_insensitive(client):
    _, u = make_user(client)
    r = client.post("/api/auth/register", json={"name": "X", "email": u["email"].upper(), "password": "S3cure-pass!"})
    assert r.status_code == 409


def test_wrong_password_and_unknown_user_same_error(client):
    _, u = make_user(client)
    a = client.post("/api/auth/login", json={"email": u["email"], "password": "wrong-password"})
    b = client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "wrong-password"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


@pytest.mark.parametrize("method,path", [
    ("post", "/api/analyze"), ("get", "/api/analysis/history"), ("get", "/api/analysis/1"),
    ("delete", "/api/analysis/1"), ("post", "/api/compare-headline"), ("post", "/api/verify-claim"),
    ("get", "/api/analytics/overview"), ("get", "/api/analytics/trends"), ("get", "/api/auth/me")])
def test_protected_endpoints_require_token(client, method, path):
    assert getattr(client, method)(path).status_code == 401


def test_invalid_token_rejected(client):
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


# ------------------------------------------------------------------ ML predictions
def test_prediction_comes_from_trained_model(client, auth):
    """API output must equal what the saved pipeline itself computes - no hardcoding."""
    from ml.preprocessing import clean_text, combine
    for sample in (SENSATIONAL, WIRE_STYLE):
        r = client.post("/api/analyze", json=sample, headers=auth).json()
        p_direct = get_predictor().pipeline.predict_proba(
            [clean_text(combine(sample["headline"], sample["article_text"]))])[0][1]
        assert r["fake_probability"] == pytest.approx(round(p_direct * 100, 2), abs=0.01)


def test_multiple_inputs_give_different_sensible_results(client, auth):
    fake = client.post("/api/analyze", json=SENSATIONAL, headers=auth).json()
    real = client.post("/api/analyze", json=WIRE_STYLE, headers=auth).json()
    assert fake["fake_probability"] > real["fake_probability"]
    assert fake["risk_level"] == "High Risk" and real["risk_level"] == "Low Risk"
    assert fake["predicted_class"] == "FAKE" and real["predicted_class"] == "REAL"


def test_response_structure(client, auth):
    r = client.post("/api/analyze", json={**SENSATIONAL, "category": "Politics"}, headers=auth)
    assert r.status_code == 201
    d = r.json()
    for k in ("analysis_id", "predicted_class", "risk_level", "confidence_score", "explanation", "model_version",
              "suspicious_phrases", "result_json"):
        assert k in d
    rj = d["result_json"]
    assert rj["linguistic_indicators"] and rj["recommendations"] and rj["model_limitations"]
    assert "not the probability" in rj["disclaimer"] or "not a fact-check" in rj["disclaimer"]
    assert 50 <= d["confidence_score"] <= 100
    assert d["category"] == "Politics"


def test_short_input_warns(client, auth):
    r = client.post("/api/analyze", json={"headline": "Local team wins big game"}, headers=auth).json()
    assert any("short" in w.lower() for w in r["result_json"]["warnings"])


@pytest.mark.parametrize("body", [
    {"headline": "abc"}, {"headline": ""}, {"headline": "x" * 501},
    {"headline": "Valid headline here", "article_text": "y" * 50_001},
    {"headline": "Valid headline here", "category": "Nonsense"}, {}])
def test_analyze_validation(client, auth, body):
    assert client.post("/api/analyze", json=body, headers=auth).status_code == 422


def test_non_english_input_gives_clear_error(client, auth):
    r = client.post("/api/analyze", json={"headline": "यह एक परीक्षण शीर्षक है"}, headers=auth)
    assert r.status_code == 422 and "English" in r.json()["detail"]


def test_html_is_stored_verbatim_not_executed(client, auth):
    h = "<script>alert(1)</script> Big news today"
    d = client.post("/api/analyze", json={"headline": h, "article_text": "Officials said the plan would cost $5 million."}, headers=auth).json()
    assert d["headline"] == h          # stored as plain text; React escapes it on render


def test_non_text_input_rejected(client, auth):
    r = client.post("/api/analyze", json={"headline": "12345 67890 !!!!!", "article_text": "@@@ ### $$$"}, headers=auth)
    assert r.status_code == 422


# ------------------------------------------------------------------ history + isolation
def test_history_search_pagination_delete(client, auth):
    for i in range(3):
        client.post("/api/analyze", json={**WIRE_STYLE, "headline": f"Transportation bill hearing number {i}"}, headers=auth)
    client.post("/api/analyze", json=SENSATIONAL, headers=auth)
    h = client.get("/api/analysis/history", headers=auth).json()
    assert h["total"] == 4
    assert client.get("/api/analysis/history?search=Transportation", headers=auth).json()["total"] == 3
    assert client.get("/api/analysis/history?risk=High Risk", headers=auth).json()["total"] == 1
    assert len(client.get("/api/analysis/history?page=1&page_size=2", headers=auth).json()["items"]) == 2
    aid = h["items"][0]["analysis_id"]
    assert client.get(f"/api/analysis/{aid}", headers=auth).status_code == 200
    assert client.delete(f"/api/analysis/{aid}", headers=auth).status_code == 204
    assert client.get(f"/api/analysis/{aid}", headers=auth).status_code == 404
    assert client.get("/api/analysis/history", headers=auth).json()["total"] == 3


def test_search_is_injection_safe(client, auth):
    r = client.get("/api/analysis/history", params={"search": "'; DROP TABLE users; --"}, headers=auth)
    assert r.status_code == 200 and r.json()["total"] == 0
    assert client.get("/api/health").status_code == 200
    make_user(client)         # users table still works


def test_user_data_isolation(client):
    a, _ = make_user(client, "Alice")
    b, _ = make_user(client, "Bob")
    aid = client.post("/api/analyze", json=SENSATIONAL, headers=a).json()["analysis_id"]
    client.post("/api/compare-headline", json={**WIRE_STYLE}, headers=a)
    client.post("/api/verify-claim", json={"claim": "The Great Wall of China is visible from the Moon"}, headers=a)
    # Bob cannot read or delete Alice's record, and gets the same 404 as for a non-existent ID
    assert client.get(f"/api/analysis/{aid}", headers=b).status_code == 404
    assert client.delete(f"/api/analysis/{aid}", headers=b).status_code == 404
    assert client.get("/api/analysis/history", headers=b).json()["total"] == 0
    ov = client.get("/api/analytics/overview", headers=b).json()
    assert ov["total_analyses"] == 0 and ov["headline_comparisons"] == 0 and ov["claim_verifications"] == 0
    assert client.get("/api/analytics/suspicious-phrases", headers=b).json() == []
    # ...and Alice's record survived Bob's delete attempt
    assert client.get(f"/api/analysis/{aid}", headers=a).status_code == 200


# ------------------------------------------------------------------ headline comparison
def test_headline_comparison_match_vs_mismatch(client, auth):
    good = client.post("/api/compare-headline", json=WIRE_STYLE, headers=auth).json()
    bad = client.post("/api/compare-headline", json={
        "headline": "Scientists discover new species of deep sea octopus near Antarctica",
        "article_text": WIRE_STYLE["article_text"]}, headers=auth).json()
    assert good["similarity_score"] > bad["similarity_score"]
    assert bad["match_label"] == "Weak match" and "octopus" in bad["missing_from_article"]
    assert "not evidence of misinformation" in bad["explanation"]


def test_headline_number_mismatch_flagged(client, auth):
    r = client.post("/api/compare-headline", json={
        "headline": "Bill would cost $500 billion, budget office says",
        "article_text": WIRE_STYLE["article_text"]}, headers=auth).json()
    assert r["potential_contradictions"]


# ------------------------------------------------------------------ claim verification
def test_claim_matches_reference_without_inventing_sources(client, auth):
    r = client.post("/api/verify-claim", json={"claim": "The Great Wall of China can be seen from the Moon with the naked eye."}, headers=auth).json()
    assert r["matches"] and "Great Wall" in r["matches"][0]["article_title"]
    m = r["matches"][0]
    assert m["article_url"] is None and m["publication_date"] is None and m["is_sample_record"] is True
    assert "does not confirm" in r["note"].lower() or "not confirm" in r["note"].lower()


def test_unmatched_claim_is_unverified(client, auth):
    r = client.post("/api/verify-claim", json={"claim": "The mayor of Springfield approved a new parking tariff yesterday."}, headers=auth).json()
    assert r["verification_status"] == "Could not be independently verified"


def test_claim_extraction_from_paragraph(client, auth):
    text = "Hello everyone, thanks for reading. Apollo 11 landed on the Moon on 20 July 1969. Please subscribe now."
    r = client.post("/api/verify-claim", json={"claim": text}, headers=auth).json()
    assert "Apollo" in r["extracted_claim"] and r["matches"][0]["article_title"].startswith("Apollo")


# ------------------------------------------------------------------ analytics from real records
def test_analytics_match_database(client, auth):
    client.post("/api/analyze", json={**SENSATIONAL, "category": "Politics"}, headers=auth)
    client.post("/api/analyze", json={**SENSATIONAL, "category": "Politics"}, headers=auth)
    client.post("/api/analyze", json={**WIRE_STYLE, "category": "Health"}, headers=auth)
    ov = client.get("/api/analytics/overview", headers=auth).json()
    assert ov["total_analyses"] == 3 and ov["high_risk"] == 2 and ov["low_risk"] == 1 and ov["medium_risk"] == 0
    dist = client.get("/api/analytics/risk-distribution", headers=auth).json()
    assert sum(d["count"] for d in dist) == 3 and round(sum(d["percentage"] for d in dist)) == 100
    for period in ("daily", "weekly"):
        t = client.get(f"/api/analytics/trends?period={period}&days=14", headers=auth).json()
        assert sum(x["total"] for x in t) == 3
    ph = client.get("/api/analytics/suspicious-phrases", headers=auth).json()
    assert ph and ph[0]["count"] >= 2
    cats = {c["category"]: c for c in client.get("/api/analytics/category-breakdown", headers=auth).json()}
    assert cats["Politics"]["high"] == 2 and cats["Health"]["low"] == 1


def test_analytics_empty_user(client, auth):
    assert client.get("/api/analytics/overview", headers=auth).json()["total_analyses"] == 0
    assert client.get("/api/analytics/trends?period=weekly", headers=auth).json() == []
    assert client.get("/api/analytics/trends?period=bogus", headers=auth).status_code == 422


def test_delete_updates_analytics(client, auth):
    aid = client.post("/api/analyze", json=SENSATIONAL, headers=auth).json()["analysis_id"]
    client.delete(f"/api/analysis/{aid}", headers=auth)
    assert client.get("/api/analytics/overview", headers=auth).json()["total_analyses"] == 0


def test_low_risk_article_has_no_suspicious_phrases(client, auth):
    """Regression: ordinary words must not be reported as 'suspicious' for low-risk text."""
    d = client.post("/api/analyze", json=WIRE_STYLE, headers=auth).json()
    assert d["risk_level"] == "Low Risk" and d["suspicious_phrases"] == []
    assert client.get("/api/analytics/suspicious-phrases", headers=auth).json() == []
