from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models.orm import NewsAnalysis, User
from backend.schemas.schemas import AnalysisDetail, AnalysisSummary, AnalyzeIn, HistoryPage
from backend.services.security import get_current_user
from ml.predict import ModelNotAvailable, get_predictor, load_metrics

router = APIRouter(prefix="/api", tags=["News Analysis"])


@router.post("/analyze", response_model=AnalysisDetail, status_code=201)
def analyze(body: AnalyzeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        result = get_predictor().predict(body.headline, body.article_text)   # real trained model
        limitations = load_metrics().get("limitations", [])
    except ModelNotAvailable as e:
        raise HTTPException(503, str(e))
    except ValueError as e:
        raise HTTPException(422, str(e))
    result["model_limitations"] = limitations
    row = NewsAnalysis(
        user_id=user.user_id, headline=body.headline, article_text=body.article_text,
        predicted_class=result["predicted_class"], risk_level=result["risk_level"],
        confidence_score=result["confidence_score"], explanation=result["explanation"],
        fake_probability=result["fake_probability"], category=body.category,
        model_version=result["model_version"], suspicious_phrases=result["suspicious_phrases"],
        result_json=result)
    db.add(row)
    db.commit()
    return row


@router.get("/analysis/history", response_model=HistoryPage)
def history(search: str = Query("", max_length=100), risk: str | None = None,
            page: int = Query(1, ge=1), page_size: int = Query(10, ge=1, le=50),
            user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = select(NewsAnalysis).where(NewsAnalysis.user_id == user.user_id)
    if search.strip():
        like = f"%{search.strip()}%"
        q = q.where(or_(NewsAnalysis.headline.ilike(like), NewsAnalysis.article_text.ilike(like)))
    if risk:
        q = q.where(NewsAnalysis.risk_level == risk)
    total = db.scalar(select(func.count()).select_from(q.subquery()))
    items = db.scalars(q.order_by(NewsAnalysis.created_at.desc(), NewsAnalysis.analysis_id.desc())
                       .offset((page - 1) * page_size).limit(page_size)).all()
    return HistoryPage(items=[AnalysisSummary.model_validate(i) for i in items],
                       total=total, page=page, page_size=page_size)


def _own(db, user, analysis_id):
    row = db.get(NewsAnalysis, analysis_id)
    if row is None or row.user_id != user.user_id:       # 404 (not 403) so IDs can't be probed
        raise HTTPException(404, "Analysis not found")
    return row


@router.get("/analysis/{analysis_id}", response_model=AnalysisDetail)
def get_analysis(analysis_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _own(db, user, analysis_id)


@router.delete("/analysis/{analysis_id}", status_code=204)
def delete_analysis(analysis_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_own(db, user, analysis_id))
    db.commit()
