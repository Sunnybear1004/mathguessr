from fastapi import APIRouter

from app.core.config import settings
from app.core.sandbox import run_limited
from app.database.schemas import CheckValidateRequest, GenerateRequest
from app.mathematics.symbolic import MathInputError

router = APIRouter(prefix="/api/conjecture", tags=["conjecture"])


def _ai_timeout() -> float:
    # AI 호출 + 분석 + 예비 검증 3회
    return (settings.llm_timeout if settings.ai_enabled else 0) + 25 + 3 * settings.verify_time_budget


@router.post("/generate")
def generate_conjectures(req: GenerateRequest):
    if req.input is None and not (req.topic and req.topic.strip()):
        raise MathInputError("수열/정수 범위 입력 또는 탐구 주제가 필요합니다.")
    return run_limited(
        "generate_job",
        _ai_timeout(),
        inp=req.input.model_dump() if req.input else None,
        topic=req.topic,
        guidance=req.guidance,
    )


@router.post("/validate")
def validate(req: CheckValidateRequest):
    return run_limited("validate_job", 15, expression=req.expression, inp=req.input.model_dump() if req.input else None)
