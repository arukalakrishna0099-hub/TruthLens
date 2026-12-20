from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models.orm import ClaimVerification, User
from backend.schemas.schemas import ClaimIn
from backend.services.nlp_similarity import verify_claim
from backend.services.security import get_current_user

router = APIRouter(prefix="/api", tags=["Claim Verification"])


@router.post("/verify-claim", status_code=201)
def verify(body: ClaimIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = verify_claim(db, body.claim)
    top = result["matches"][0] if result["matches"] else None
    row = ClaimVerification(user_id=user.user_id, submitted_claim=body.claim,
                            matching_reference=top["article_title"] if top else None,
                            similarity_score=result["best_similarity"],
                            verification_status=result["verification_status"])
    db.add(row)
    db.commit()
    return {"verification_id": row.verification_id, "created_at": row.created_at, **result}
