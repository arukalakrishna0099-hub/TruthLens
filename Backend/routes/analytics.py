"""Analytics are computed live from the signed-in user's own database records."""
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models.orm import ClaimVerification, HeadlineComparison, NewsAnalysis, User
from backend.services.security import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])
LEVELS = ["Low Risk", "Medium Risk", "High Risk"]


def _utc(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _counts(db, uid):
    rows = db.execute(select(NewsAnalysis.risk_level, func.count()).where(NewsAnalysis.user_id == uid)
                      .group_by(NewsAnalysis.risk_level)).all()
    c = {lvl: 0 for lvl in LEVELS}
    c.update({k: v for k, v in rows})
    return c


@router.get("/overview")
def overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = _counts(db, user.user_id)
    total = sum(c.values())
    avg = db.scalar(select(func.avg(NewsAnalysis.confidence_score)).where(NewsAnalysis.user_id == user.user_id))
    last = db.scalar(select(func.max(NewsAnalysis.created_at)).where(NewsAnalysis.user_id == user.user_id))
    return {
        "total_analyses": total, "low_risk": c["Low Risk"], "medium_risk": c["Medium Risk"],
        "high_risk": c["High Risk"], "average_confidence": round(float(avg), 2) if avg else 0.0,
        "headline_comparisons": db.scalar(select(func.count()).select_from(HeadlineComparison)
                                          .where(HeadlineComparison.user_id == user.user_id)),
        "claim_verifications": db.scalar(select(func.count()).select_from(ClaimVerification)
                                         .where(ClaimVerification.user_id == user.user_id)),
        "last_analysis_at": last,
    }


@router.get("/risk-distribution")
def risk_distribution(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = _counts(db, user.user_id)
    total = sum(c.values())
    return [{"risk_level": k, "count": c[k], "percentage": round(100 * c[k] / total, 1) if total else 0.0}
            for k in LEVELS]


@router.get("/trends")
def trends(period: str = Query("daily", pattern="^(daily|weekly)$"), days: int = Query(30, ge=1, le=365),
           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = db.execute(select(NewsAnalysis.created_at, NewsAnalysis.risk_level)
                      .where(NewsAnalysis.user_id == user.user_id, NewsAnalysis.created_at >= since)).all()
    buckets = defaultdict(lambda: {lvl: 0 for lvl in LEVELS})
    for created, level in rows:
        d = _utc(created).date()
        if period == "weekly":
            d = d - timedelta(days=d.weekday())            # Monday of that week
        buckets[d][level] += 1
    if period == "daily":                                   # fill empty days so charts have a continuous axis
        today = datetime.now(timezone.utc).date()
        for i in range(days):
            buckets[today - timedelta(days=i)]
    return [{"date": d.isoformat(), "total": sum(v.values()), "low": v["Low Risk"],
             "medium": v["Medium Risk"], "high": v["High Risk"]} for d, v in sorted(buckets.items())]


@router.get("/suspicious-phrases")
def suspicious_phrases(limit: int = Query(10, ge=1, le=50), user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    cnt = Counter()
    for (phrases,) in db.execute(select(NewsAnalysis.suspicious_phrases).where(NewsAnalysis.user_id == user.user_id)):
        cnt.update(set(phrases or []))
    return [{"phrase": p, "count": n} for p, n in cnt.most_common(limit)]


@router.get("/category-breakdown")
def category_breakdown(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.execute(select(NewsAnalysis.category, NewsAnalysis.risk_level, func.count())
                      .where(NewsAnalysis.user_id == user.user_id)
                      .group_by(NewsAnalysis.category, NewsAnalysis.risk_level)).all()
    out = defaultdict(lambda: {"low": 0, "medium": 0, "high": 0})
    key = {"Low Risk": "low", "Medium Risk": "medium", "High Risk": "high"}
    for cat, lvl, n in rows:
        out[cat][key[lvl]] += n
    return [{"category": c, **v, "total": sum(v.values())} for c, v in sorted(out.items())]
