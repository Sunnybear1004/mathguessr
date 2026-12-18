from fastapi import APIRouter

from app.core.config import settings
from app.core.sandbox import run_limited
from app.database.schemas import ExplainRequest

router = APIRouter(prefix="/api/math", tags=["explanation"])


@router.post("/explain")
def explain_conjecture(req: ExplainRequest):
    return run_limited(
        "explain_job",
        (settings.llm_timeout if settings.ai_enabled else 0) + 40,
        conjecture=req.conjecture,
        verification=req.verification,
        inp=req.input.model_dump() if req.input else None,
    )
