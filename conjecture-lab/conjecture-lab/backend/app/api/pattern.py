from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.sandbox import run_limited
from app.database.schemas import PatternRequest
from app.mathematics.symbolic import SYNTAX_HELP

router = APIRouter(prefix="/api/pattern", tags=["pattern"])
ANALYZE_TIMEOUT = 25


class RegressionRequest(BaseModel):
    points: list[list[float]] = Field(..., min_length=4, max_length=200)
    max_degree: int = Field(3, ge=1, le=3)
    guidance: str = Field("", max_length=500)


@router.post("/analyze")
def analyze_pattern(req: PatternRequest):
    return run_limited("analyze_job", ANALYZE_TIMEOUT, inp=req.input.model_dump(), options=req.options.model_dump())


@router.post("/regression")
def regression(req: RegressionRequest):
    timeout = 30 + (settings.llm_timeout if settings.ai_enabled else 0)
    return run_limited(
        "regression_job", timeout, points=req.points, max_degree=req.max_degree, guidance=req.guidance
    )


@router.get("/syntax")
def syntax():
    return SYNTAX_HELP
