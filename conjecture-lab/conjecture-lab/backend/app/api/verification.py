from fastapi import APIRouter

from app.core.config import settings
from app.core.sandbox import run_limited
from app.database.schemas import VerifyRequest

router = APIRouter(prefix="/api/conjecture", tags=["verification"])


@router.post("/verify")
def verify_conjecture(req: VerifyRequest):
    # 수치 탐색은 verify_time_budget 안에서 스스로 멈추고, 증명 시도 등을 위해 여유를 둔다
    return run_limited(
        "verify_job",
        settings.verify_time_budget + 20,
        statement=req.statement,
        inp=req.input.model_dump() if req.input else None,
        start=req.start,
        end=req.end,
        max_counterexamples=req.max_counterexamples,
    )
