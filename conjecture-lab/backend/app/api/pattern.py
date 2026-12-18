from fastapi import APIRouter

from app.core.sandbox import run_limited
from app.database.schemas import PatternRequest
from app.mathematics.symbolic import SYNTAX_HELP

router = APIRouter(prefix="/api/pattern", tags=["pattern"])
ANALYZE_TIMEOUT = 25


@router.post("/analyze")
def analyze_pattern(req: PatternRequest):
    return run_limited("analyze_job", ANALYZE_TIMEOUT, inp=req.input.model_dump(), options=req.options.model_dump())


@router.get("/syntax")
def syntax():
    return SYNTAX_HELP
