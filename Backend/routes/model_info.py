from fastapi import APIRouter, HTTPException

from ml.predict import MODEL_PATH, ModelNotAvailable, get_predictor, load_metrics

router = APIRouter(prefix="/api/model", tags=["Model Information"])


@router.get("/metrics")
def metrics():
    try:
        return load_metrics()
    except ModelNotAvailable as e:
        raise HTTPException(503, str(e))


@router.get("/status")
def status():
    try:
        p = get_predictor()
        m = load_metrics()
        return {"loaded": True, "model_version": p.version, "model_name": p.model_name,
                "trained_on": m.get("trained_on"), "vocabulary_size": int(len(p.feature_names)),
                "test_accuracy": m["test_metrics"]["accuracy"], "model_file": MODEL_PATH.name}
    except ModelNotAvailable as e:
        return {"loaded": False, "detail": str(e)}
