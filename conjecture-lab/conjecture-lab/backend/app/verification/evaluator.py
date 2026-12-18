"""추측 검증 총괄: 수치 검증 → 반례 탐색 → (가능한 경우에만) 엄밀한 판정."""
from __future__ import annotations

import re

import sympy as sp

from app.core.config import settings
from app.mathematics.sequence import SequenceSource
from app.mathematics.symbolic import MathInputError, n, parse_statement, statement_latex
from app.verification.counterexample import search
from app.verification.proof_helper import (
    modular_proof,
    recurrence_induction,
    sum_induction_steps,
    symbolic_identity,
)

STATUSES = ("PROVEN", "SUPPORTED", "REFUTED", "UNVERIFIED")


def parse_with_source(text: str, src: SequenceSource | None):
    uses_a = bool(re.search(r"\ba\s*\(", text or ""))
    if uses_a and src is None:
        raise MathInputError("명제에 a(n)이 있습니다. a(n)을 정의할 수열 입력이 필요합니다.")
    extra = {"a": src.as_sympy_function()} if (uses_a and src is not None) else {}
    st = parse_statement(text, extra)
    free = st.lhs.free_symbols | (st.rhs.free_symbols if st.rhs is not None else set())
    if free - {n}:
        raise MathInputError(
            "명제의 자유 변수는 n 하나여야 합니다 (합 기호 안의 k 등은 괜찮습니다). 발견: "
            + ", ".join(sorted(str(s) for s in free - {n}))
        )
    return st, uses_a


def _symbolic_version(text: str, src: SequenceSource):
    """a(n)을 일반항 식으로 바꾼 명제 (일반항이 알려진 수열만)."""
    lam = sp.Lambda(n, src.rule)
    return parse_statement(text, {"a": lam})


def verify(
    statement: str,
    src: SequenceSource | None,
    start: int,
    end: int,
    max_counterexamples: int = 10,
    try_proof: bool = True,
) -> dict:
    if end < start:
        raise MathInputError("검증 범위의 끝은 시작보다 크거나 같아야 합니다.")
    if end - start + 1 > settings.max_verify_span:
        raise MathInputError(f"검증 범위는 최대 {settings.max_verify_span}개 값까지입니다.")
    if abs(start) > 10**7 or abs(end) > 10**7:
        raise MathInputError("검증 범위는 ±10^7 이내여야 합니다.")
    max_counterexamples = max(1, min(int(max_counterexamples), 50))

    st, uses_a = parse_with_source(statement, src)
    if uses_a and src is not None and not src.is_unbounded():
        if end > src.end:
            end_note = f"입력 데이터가 a({src.end})까지만 있어 그 이후는 검사할 수 없습니다."
        else:
            end_note = None
    else:
        end_note = None

    res = search(st, start, end, max_counterexamples, settings.verify_time_budget)
    notes: list[str] = []
    if end_note:
        notes.append(end_note)
    if res.stopped_reason:
        notes.append(res.stopped_reason)
    if res.undefined:
        notes.append(f"{len(res.undefined)}개의 n에서 값이 정의되지 않아 검사에서 제외했습니다.")

    proof = None
    refuted_by_proof = None
    if try_proof and not res.counterexamples:
        st_sym = st
        can_symbolic = True
        if uses_a:
            if src is not None and src.rule is not None:
                st_sym = _symbolic_version(statement, src)
            elif src is not None and src.recurrence is not None:
                proof = recurrence_induction(st, src)
                can_symbolic = False
            else:
                can_symbolic = False
                notes.append("수열이 항 목록으로만 주어져 있어 입력 범위 밖에 대해서는 증명할 수 없습니다.")
        if can_symbolic and proof is None:
            proof = symbolic_identity(st_sym)
            if proof is None:
                mp = modular_proof(st_sym)
                if mp and "refuted_residue" not in mp:
                    proof = mp
                elif mp:
                    refuted_by_proof = mp
            if proof is not None:
                ind = sum_induction_steps(st_sym)
                if ind:
                    proof["alternative"] = ind

    if res.counterexamples:
        status = "REFUTED"
        headline = f"반례 발견: n = {res.counterexamples[0]['n']}"
    elif proof is not None:
        status = "PROVEN"
        headline = f"증명 확인 — {proof['method']}"
    elif res.checked > 0:
        status = "SUPPORTED"
        headline = f"n = {start} ~ {res.last_checked} 범위에서 {res.passed}개 값 모두 성립 (증명 아님)"
    else:
        status = "UNVERIFIED"
        headline = "검사할 수 있는 값이 없었습니다."

    if status == "SUPPORTED":
        notes.append("지정한 범위에서만 확인한 결과입니다. 수치 실험은 증명이 아닙니다.")
    if refuted_by_proof:
        notes.append(f"나머지 {refuted_by_proof['refuted_residue']}인 경우 성립하지 않는 것으로 보입니다.")

    return {
        "statement": statement,
        "statement_latex": statement_latex(st),
        "status": status,
        "headline": headline,
        "range": {"start": start, "end": end, "last_checked": res.last_checked},
        "checked": res.checked,
        "passed": res.passed,
        "counterexamples": res.counterexamples,
        "undefined": res.undefined[:20],
        "series": res.series,
        "relation": st.op,
        "proof": proof,
        "notes": notes,
        "elapsed_seconds": res.elapsed,
    }
