"""CONJECTURE LAB — FastAPI 진입점.

실행:  uvicorn app.main:app --reload --port 8000   (backend 폴더에서)
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import conjecture, explanation, pattern, research, verification
from app.core.config import settings
from app.core.sandbox import ComputationError
from app.database.connection import init_db
from app.mathematics.symbolic import MathInputError, OutOfDataError

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="CONJECTURE LAB API",
    description="Discover. Conjecture. Verify. Understand.",
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(MathInputError)
async def math_input_error(_: Request, exc: MathInputError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(OutOfDataError)
async def out_of_data(_: Request, exc: OutOfDataError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(ComputationError)
async def computation_error(_: Request, exc: ComputationError):
    return JSONResponse(status_code=500, content={"detail": f"계산 중 오류가 발생했습니다: {exc}"})


@app.exception_handler(RecursionError)
async def too_deep(_: Request, exc: RecursionError):
    return JSONResponse(status_code=422, content={"detail": "식이 너무 복잡합니다."})


@app.get("/api/health")
def health():
    # API 키 자체는 절대 반환하지 않는다
    return {
        "status": "ok",
        "ai_enabled": settings.ai_enabled,
        "ai_provider": settings.llm_provider if settings.ai_enabled else None,
        "ai_model": settings.llm_model if settings.ai_enabled else None,
        "limits": {
            "max_terms": settings.max_terms,
            "max_range": settings.max_range,
            "max_verify_span": settings.max_verify_span,
            "verify_time_budget": settings.verify_time_budget,
        },
    }


for r in (pattern.router, conjecture.router, verification.router, explanation.router, research.router):
    app.include_router(r)
