"""TruthLens FastAPI application.   Run:  uvicorn backend.main:app --reload"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.config import CORS_ORIGINS
from backend.database.db import SessionLocal, init_db
from backend.routes import analysis, analytics, auth, claims, compare, model_info
from backend.services.reference_seed import seed_reference_sources
from ml.predict import ModelNotAvailable, get_predictor

log = logging.getLogger("truthlens")
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with SessionLocal() as db:
        seed_reference_sources(db)
    try:
        get_predictor()                 # load the trained model once at start-up
        log.info("Model loaded")
    except ModelNotAvailable as e:
        log.error("%s", e)
    yield


app = FastAPI(title="TruthLens API", version="1.0.0", lifespan=lifespan,
              description="AI-generated misinformation risk assessments (not definitive fact-checking).")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])

for r in (auth, analysis, compare, claims, analytics, model_info):
    app.include_router(r.router)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    msgs = [f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": "; ".join(msgs)})


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception("Unhandled error")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/api/health", tags=["Health"])
def health():
    return {"status": "ok"}


# Serve the built React app from the same origin (used on Replit). API routes win over this.
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        f = FRONTEND_DIST / path
        return FileResponse(f if f.is_file() else FRONTEND_DIST / "index.html")
