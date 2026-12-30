"""샌드박스 프로세스에서 실행되는 작업들. 인자와 반환값은 모두 JSON 호환 값이다."""
from __future__ import annotations

from app.mathematics.analyzer import analyze
from app.mathematics.sequence import SequenceSource, build_source


def _src(inp: dict | None) -> SequenceSource | None:
    if not inp:
        return None
    return build_source(
        inp.get("kind", "terms"),
        text=inp.get("text", ""),
        start=inp.get("start", 1),
        count=inp.get("count", 15),
        initial=inp.get("initial", ""),
        range_start=inp.get("range_start", 1),
        range_end=inp.get("range_end", 100),
    )


def analyze_job(inp: dict, options: dict | None = None) -> dict:
    return analyze(_src(inp), options)


def generate_job(inp: dict | None, topic: str | None, guidance: str) -> dict:
    from app.ai.generator import generate

    src = _src(inp)
    analysis = analyze(src) if src is not None else None  # 클라이언트 값을 믿지 않고 다시 계산
    return generate(analysis, _src(inp) if src is not None else None, topic, guidance)


def validate_job(expression: str, inp: dict | None) -> dict:
    from app.ai.generator import validate_check

    return validate_check(expression, _src(inp))


def verify_job(statement: str, inp: dict | None, start: int, end: int, max_counterexamples: int) -> dict:
    from app.verification.evaluator import verify

    return verify(statement, _src(inp), start, end, max_counterexamples)


def explain_job(conjecture: dict, verification: dict | None, inp: dict | None) -> dict:
    from app.ai.explainer import explain

    src = _src(inp)
    analysis = analyze(src) if src is not None else None
    return explain(conjecture, verification, analysis, _src(inp))


def regression_job(points: list, max_degree: int = 3, guidance: str = "") -> dict:
    from app.ai.regression_interpreter import interpret
    from app.mathematics.regression import analyze_points

    res = analyze_points(points, max_degree)  # 오차·R²·AIC는 엔진이 계산
    res["interpretation"] = interpret(res, guidance)  # AI는 해석만
    return res
