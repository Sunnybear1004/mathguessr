"""수학적 원리 분석기.

결과는 세 출처를 분명히 구분해 돌려준다.
- engine_proof : 수학 엔진이 각 단계를 계산으로 확인한 증명 (있을 때만)
- proof        : AI가 작성한 증명 초안 (status = "ai_draft") 또는 자동 증명 불가 안내
- 그 밖의 설명  : AI 또는 오프라인 템플릿
"""
from __future__ import annotations

import json

from app.ai.client import AIResponseError, AIUnavailable, complete_json
from app.ai.prompts import EXPLAINER_SYSTEM
from app.core.config import settings
from app.mathematics.sequence import SequenceSource
from app.mathematics.symbolic import MathInputError, statement_latex
from app.verification.evaluator import parse_with_source
from app.verification.proof_helper import (
    modular_proof,
    recurrence_induction,
    sum_induction_steps,
    symbolic_identity,
)

CONCEPT_NOTES = {
    "유한차분법": "이웃한 항의 차를 반복해서 구하는 방법입니다. k차 다항식 수열은 k번째 차분이 일정합니다.",
    "다항식 보간": "주어진 점들을 모두 지나는 다항식을 찾는 방법입니다 (Lagrange, Newton 공식).",
    "수학적 귀납법": "n = 시작값에서 성립하고, n = m에서 성립하면 n = m+1에서도 성립함을 보여 모든 n에 대해 증명합니다.",
    "점화식": "앞의 항들로 다음 항을 정하는 규칙입니다.",
    "나머지 연산": "정수를 m으로 나눈 나머지만 보는 계산입니다. 합과 곱이 나머지와 잘 맞물립니다.",
    "합동식": "a ≡ b (mod m)은 a − b가 m의 배수라는 뜻입니다.",
    "최대공약수": "두 정수를 모두 나누는 가장 큰 수입니다. 유클리드 호제법으로 구합니다.",
    "소수": "1과 자기 자신만을 약수로 갖는 1보다 큰 자연수입니다.",
    "시그마(Σ) 계산": "여러 항의 합을 Σ 기호로 나타내고 공식으로 계산합니다.",
    "망원 합": "F(k) − F(k−1) 꼴의 합은 중간 항이 모두 지워져 F(n) − F(시작−1)만 남습니다.",
}


def engine_proof_for(expression: str, src: SequenceSource | None) -> dict | None:
    try:
        st, uses_a = parse_with_source(expression, src)
    except MathInputError:
        return None
    if uses_a and src is not None and src.recurrence is not None:
        p = recurrence_induction(st, src)
        if p:
            return {**p, "engine_checked": True}
        return None
    if uses_a:
        if src is None or src.rule is None:
            return None
        from app.verification.evaluator import _symbolic_version

        st = _symbolic_version(expression, src)
    ind = sum_induction_steps(st)
    if ind:
        return ind
    for fn in (modular_proof, symbolic_identity):
        p = fn(st)
        if p and "refuted_residue" not in p:
            return {**p, "engine_checked": True}
    return None


def _offline(conj: dict, verification: dict | None, analysis: dict | None, eproof: dict | None) -> dict:
    status = (verification or {}).get("status") or (conj.get("precheck") or {}).get("status", "UNVERIFIED")
    derivation = []
    if analysis and analysis.get("finite_differences"):
        fd = analysis["finite_differences"]
        derivation.append({"title": "차분표 관찰", "latex": r"\Delta a_n = a_{n+1} - a_n", "explanation": fd["note"]})
        poly = analysis.get("polynomial") or {}
        if poly.get("found"):
            derivation.append({
                "title": "Newton 전진차분 공식",
                "latex": poly["newton"]["latex"],
                "explanation": "첫 항과 각 단계 차분의 첫 값을 이항계수와 곱해 더하면 일반항이 됩니다.",
            })
            derivation.append({"title": "전개하여 정리", "latex": f"a_n = {poly['latex']}", "explanation": poly["unique_note"]})
        if analysis.get("partial_sum"):
            ps = analysis["partial_sum"]
            derivation.append({
                "title": "부분합 계산",
                "latex": rf"S_n = {ps['latex']}",
                "explanation": "Σk, Σk², Σk³ 공식을 이용해 일반항을 항별로 더한 결과입니다.",
            })
    if status == "REFUTED":
        ce = ((verification or {}).get("counterexamples") or (conj.get("precheck") or {}).get("counterexamples") or [{}])[0]
        proof = {
            "status": "refuted",
            "method": "반례",
            "steps": [{
                "latex": f"n = {ce.get('n')}",
                "justification": f"엔진 계산 결과 좌변 {ce.get('lhs')}, 우변 {ce.get('rhs')}로 명제가 성립하지 않습니다.",
                "uncertain": False,
            }],
            "conclusion": "반례가 하나라도 있으면 '모든 n'에 대한 명제는 거짓입니다.",
        }
    elif eproof:
        proof = None
    else:
        proof = {
            "status": "not_available",
            "method": "증명 방향 제안",
            "steps": [],
            "conclusion": (
                "엔진이 자동으로 증명할 수 있는 형태가 아닙니다. 다음 방법을 시도해 보세요: "
                "① 작은 n부터 수학적 귀납법 ② 나머지(mod)별 경우 나누기 ③ 식을 인수분해해 성질 찾기. "
                "AI를 연결하면 단계별 증명 초안을 받을 수 있습니다."
            ),
        }
    return {
        "definition": conj.get("statement", ""),
        "definition_latex": conj.get("latex", ""),
        "origin": conj.get("rationale", ""),
        "concepts": [{"name": c, "description": CONCEPT_NOTES.get(c, "")} for c in conj.get("concepts", [])],
        "derivation": derivation,
        "proof": proof,
        "alternative_proofs": (
            [{"method": "망원 합", "outline": "S(n) − S(n−1) = a(n)이고 S(시작−1) = 0임을 보이면 합 공식이 증명됩니다."}]
            if eproof and "귀납" in eproof.get("method", "")
            else []
        ),
        "related_properties": [],
        "extensions": conj.get("follow_up_questions", []),
    }


def explain(conj: dict, verification: dict | None, analysis: dict | None, src: SequenceSource | None) -> dict:
    expr = (conj.get("check") or {}).get("expression", "")
    eproof = engine_proof_for(expr, src) if expr else None
    if verification and verification.get("status") == "REFUTED":
        eproof = None
    latex = ""
    if expr:
        try:
            latex = statement_latex(parse_with_source(expr, src)[0])
        except MathInputError:
            pass
    warnings: list[str] = []
    body: dict | None = None
    mode = "offline"
    if settings.ai_enabled:
        payload = {
            "conjecture": {k: conj.get(k) for k in ("title", "statement", "latex", "check", "rationale", "conditions", "concepts")},
            "engine_verification": {
                k: (verification or {}).get(k) for k in ("status", "headline", "range", "checked", "counterexamples", "notes")
            } if verification else conj.get("precheck"),
            "engine_proof_available": bool(eproof),
            "analysis_summary": (analysis or {}).get("summary"),
        }
        try:
            body = complete_json(EXPLAINER_SYSTEM, "다음 추측의 수학적 원리를 분석하세요.\n" + json.dumps(payload, ensure_ascii=False, default=str), 6000)
            if not isinstance(body, dict):
                raise AIResponseError("AI 응답 형식 오류")
            mode = "ai"
            if isinstance(body.get("proof"), dict):
                body["proof"]["status"] = "ai_draft"
        except (AIUnavailable, AIResponseError) as exc:
            warnings.append(f"{exc} 오프라인 설명으로 대신합니다.")
            body = None
    if body is None:
        body = _offline(conj, verification, analysis, eproof)
    return {
        "mode": mode,
        "conjecture_id": conj.get("id"),
        "statement_latex": latex,
        "engine_status": (verification or {}).get("status") or (conj.get("precheck") or {}).get("status"),
        "engine_proof": eproof,
        **body,
        "warnings": warnings,
    }
