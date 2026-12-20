from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models.orm import HeadlineComparison, User
from backend.schemas.schemas import CompareIn
from backend.services.nlp_similarity import compare_headline_article
from backend.services.security import get_current_user
from ml.predict import ModelNotAvailable

router = APIRouter(prefix="/api", tags=["Headline Comparison"])


@router.post("/compare-headline", status_code=201)
def compare_headline(body: CompareIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        result = compare_headline_article(body.headline, body.article_text)
    except ModelNotAvailable as e:
        raise HTTPException(503, str(e))
    row = HeadlineComparison(user_id=user.user_id, headline=body.headline, article_text=body.article_text,
                             similarity_score=result["similarity_score"],
                             comparison_result=result["explanation"])
    db.add(row)
    db.commit()
    return {"comparison_id": row.comparison_id, "created_at": row.created_at, **result}
