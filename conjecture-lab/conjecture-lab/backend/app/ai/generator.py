"""추측 생성기.

- AI 모드: 엔진 분석 결과를 LLM에 전달해 추측 3개를 JSON으로 받는다.
- 오프라인 모드(API 키 없음 또는 AI 오류): 엔진 분석 결과에서 규칙 기반으로 추측을 만든다.
어느 경우든 생성 직후 엔진이 작은 범위에서 '예비 검증'을 실행해 결과를 붙인다.
AI가 붙인 상태 값은 사용하지 않는다.
"""
from __future__ import annotations

import json
import uuid

import sympy as sp

from app.ai.client import AIResponseError, AIUnavailable, complete_json
from app.ai.prompts import GENERATOR_SYSTEM
from app.core.config import settings
from app.mathematics.sequence import SequenceSource
from app.mathematics.symbolic import MathInputError, OutOfDataError, n, to_latex
from app.verification.evaluator import parse_with_source, verify

PRECHECK_SPAN = 100


def compact_analysis(analysis: dict) -> dict:
    """프롬프트에 넣을 분석 결과 요약 (토큰 절약)."""
    a = analysis or {}
    out = {
        "source": a.get("source"),
        "terms": [f"a({t['n']})={t['value']}" for t in a.get("terms", [])[:30]],
        "summary": a.get("summary"),
        "limitations": a.get("limitations"),
    }
    if "finite_differences" in a:
        fd = a["finite_differences"]
        out["finite_differences"] = {k: fd.get(k) for k in ("constant_level", "degree_candidate", "confidence", "note")}
    if "polynomial" in a:
        p = a["polynomial"]
        out["polynomial"] = {k: p.get(k) for k in ("found", "expression", "degree", "verified_on_extra", "unique_note")}
    for key in ("partial_sum", "recurrences", "ratios"):
        if key in a:
            out[key] = a[key]
    nt = a.get("number_theory")
    if nt:
        out["number_theory"] = {
            k: nt.get(k)
            for k in ("prime_count", "all_prime", "gcd_all", "consecutive_coprime", "all_squares", "strictly_increasing")
        }
        out["number_theory"]["mod_patterns"] = [
            {k: mp[k] for k in ("modulus", "distinct_residues", "period", "constant")}
            for mp in nt.get("mod_patterns", [])
            if mp["constant"] or (mp["period"] and mp["period"] <= 6) or mp["missing_residues"]
        ]
        out["number_theory"]["factorizations"] = [f.get("latex") for f in nt.get("factorizations", [])[:8]]
    ra = a.get("range_analysis")
    if ra:
        out["range_analysis"] = {
            k: ra.get(k)
            for k in (
                "range", "prime_count", "max_gap", "max_gap_between", "gap_histogram",
                "twin_prime_count", "prime_mod4", "prime_mod6", "pnt_estimate",
            )
        }
    return out


def _norm(c: dict, source: str) -> dict:
    check = c.get("check") or {}
    if isinstance(check, str):
        check = {"expression": check}
    try:
        start = int(check.get("start", 1))
    except (TypeError, ValueError):
        start = 1
    novelty = c.get("novelty", "unverified")
    if novelty not in ("known", "unverified"):
        novelty = "unverified"
    return {
        "id": uuid.uuid4().hex[:10],
        "title": str(c.get("title", "제목 없는 추측"))[:120],
        "statement": str(c.get("statement", "")),
        "latex": str(c.get("latex", "")),
        "check": {"expression": str(check.get("expression", "")).strip(), "start": start},
        "rationale": str(c.get("rationale", "")),
        "conditions": str(c.get("conditions", "")),
        "concepts": [str(x) for x in (c.get("concepts") or [])][:8],
        "verification_method": str(c.get("verification_method", "")),
        "follow_up_questions": [str(x) for x in (c.get("follow_up_questions") or [])][:5],
        "novelty": novelty,
        "known_as": str(c.get("known_as", "") or ""),
        "source": source,
    }


def precheck(conj: dict, src: SequenceSource | None) -> dict:
    expr = conj["check"]["expression"]
    if not expr:
        return {"status": "UNVERIFIED", "headline": "엔진이 실행할 검증식이 없습니다.", "error": True}
    s = conj["check"]["start"]
    e = s + PRECHECK_SPAN - 1
    if src is not None and not src.is_unbounded() and "a(" in expr.replace(" ", ""):
        e = min(e, src.end)
    try:
        r = verify(expr, src, s, max(s, e), max_counterexamples=3)
    except (MathInputError, OutOfDataError, ValueError) as exc:
        return {"status": "UNVERIFIED", "headline": f"검증식 오류: {exc}", "error": True}
    return {
        "status": r["status"],
        "headline": r["headline"],
        "range": r["range"],
        "counterexamples": r["counterexamples"][:3],
        "statement_latex": r["statement_latex"],
    }


# ----------------------------------------------------------------- 오프라인 규칙 기반
def _poly_text(expr: str) -> str:
    return expr.replace("**", "^")


def rule_based(analysis: dict, src: SequenceSource | None) -> list[dict]:
    cands: list[tuple[int, str, dict]] = []  # (우선순위, 그룹, 추측)
    if analysis.get("range_analysis"):
        ra = analysis["range_analysis"]
        a, b = ra["range"]
        cands += [
            (1, "prime", {
                "title": "n과 2n 사이에는 항상 소수가 있다",
                "statement": "2 이상의 모든 정수 n에 대해 n보다 크고 2n보다 작은 소수가 존재한다.",
                "latex": r"\forall n \ge 2,\ \exists p \text{ prime},\ n < p < 2n",
                "check": {"expression": "nextprime(n) < 2n", "start": 2},
                "rationale": f"{a}~{b} 범위의 최대 소수 간격이 {ra['max_gap']}로, 수의 크기에 비해 작습니다.",
                "conditions": "n ≥ 2인 정수",
                "concepts": ["소수", "소수 간격", "베르트랑 공준"],
                "verification_method": "nextprime(n) < 2n 을 범위 내 모든 n에 대해 계산합니다.",
                "follow_up_questions": ["n과 3n/2 사이에도 항상 소수가 있을까?", "소수 간격은 얼마나 빨리 커질까?"],
                "novelty": "known", "known_as": "베르트랑 공준 (체비쇼프가 증명)",
            }),
            (2, "mod", {
                "title": "5 이상의 소수의 제곱에서 1을 빼면 24의 배수",
                "statement": "p가 5 이상의 소수이면 p² − 1은 24로 나누어떨어진다.",
                "latex": r"p \ge 5 \text{ prime} \Rightarrow 24 \mid p^2 - 1",
                "check": {"expression": "Mod(prime(n)^2 - 1, 24) == 0", "start": 3},
                "rationale": f"소수를 6으로 나눈 나머지가 1 또는 5에만 몰려 있습니다: {ra['prime_mod6']}",
                "conditions": "세 번째 소수(5)부터",
                "concepts": ["모듈러 산술", "소수", "인수분해 (p−1)(p+1)"],
                "verification_method": "n번째 소수 prime(n)에 대해 나머지를 계산합니다.",
                "follow_up_questions": ["p⁴ − 1은 어떤 수로 항상 나누어떨어질까?", "왜 6으로 나눈 나머지는 1 또는 5뿐일까?"],
                "novelty": "known", "known_as": "기초 정수론의 잘 알려진 성질",
            }),
            (3, "gap", {
                "title": "연속한 제곱수 사이에는 항상 소수가 있다",
                "statement": "모든 양의 정수 n에 대해 n²과 (n+1)² 사이에 소수가 적어도 하나 있다.",
                "latex": r"\pi\big((n+1)^2\big) - \pi(n^2) \ge 1",
                "check": {"expression": "primepi((n+1)^2) - primepi(n^2) >= 1", "start": 1},
                "rationale": "범위 안에서 소수 밀도가 완만하게 줄어들 뿐 빈 구간이 거의 없습니다.",
                "conditions": "n ≥ 1",
                "concepts": ["소수 계량 함수 π(x)", "소수 정리"],
                "verification_method": "π(x)를 계산해 각 구간의 소수 개수를 셉니다.",
                "follow_up_questions": ["구간 [n², (n+1)²] 의 소수 개수는 n에 따라 어떻게 늘어날까?"],
                "novelty": "known", "known_as": "르장드르 추측 (미해결 문제)",
            }),
        ]
        return [c for _, _, c in sorted(cands, key=lambda t: t[0])]

    start = src.start if src else 1
    poly = analysis.get("polynomial") or {}
    psum = analysis.get("partial_sum")
    nt = analysis.get("number_theory") or {}
    recs = analysis.get("recurrences") or []
    has_rule = src is not None and src.kind == "formula"
    unbounded = src is not None and src.is_unbounded()

    if poly.get("found") and not has_rule:
        p = _poly_text(poly["expression"])
        cands.append((1, "form", {
            "title": "일반항 추측",
            "statement": f"이 수열의 일반항은 a(n) = {p} 이다.",
            "latex": f"a_n = {poly['latex']}",
            "check": {"expression": f"a(n) == {p}", "start": start},
            "rationale": analysis["finite_differences"]["note"],
            "conditions": f"n ≥ {start}인 정수 (입력한 범위 밖은 미확인)",
            "concepts": ["유한차분법", "다항식 보간", "등차수열·계차수열"],
            "verification_method": "입력된 항과 비교합니다. 입력 밖의 항은 수열의 정의가 있어야 확인할 수 있습니다.",
            "follow_up_questions": ["차분이 일정해지는 단계와 다항식의 차수는 왜 같을까?", "이 일반항의 부분합은 어떤 꼴일까?"],
        }))
    if psum:
        summand = _poly_text(psum["summand"])
        S = _poly_text(psum["expression"])
        cands.append((2, "sum", {
            "title": "부분합의 닫힌 형태",
            "statement": f"첫 항부터 n번째 항까지의 합은 {S} 이다.",
            "latex": rf"\sum_{{k={start}}}^{{n}} \left({to_latex(sp.sympify(psum['summand']))}\right) = {psum['latex']}",
            "check": {"expression": f"sum({summand}, k, {start}, n) == {S}", "start": start},
            "rationale": "일반항이 다항식이면 부분합은 차수가 하나 높은 다항식이 됩니다. 엔진이 일반항을 더해 계산한 식입니다.",
            "conditions": f"n ≥ {start}인 정수",
            "concepts": ["시그마(Σ) 계산", "수학적 귀납법", "망원 합"],
            "verification_method": "수치 검증 후, 양변을 기호 계산으로 비교하거나 수학적 귀납법으로 증명합니다.",
            "follow_up_questions": ["부분합의 부분합은 몇 차 다항식일까?", "이 합을 도형(점 배열)으로 나타낼 수 있을까?"],
        }))
    # 일반항 후보가 있으면 그 식으로 명제를 세워 입력 범위 밖까지 검증·증명할 수 있게 한다
    term = _poly_text(poly["expression"]) if poly.get("found") else "a(n)"
    if nt:
        if nt.get("all_prime") and analysis.get("count", 0) >= 4 and unbounded:
            cands.append((3, "nt", {
                "title": "모든 항이 소수인가?",
                "statement": "이 수열의 모든 항은 소수이다.",
                "latex": r"a_n \text{은(는) 모든 } n \text{에서 소수}",
                "check": {"expression": f"isprime({term})", "start": start},
                "rationale": f"입력된 {analysis['count']}개 항이 모두 소수였습니다.",
                "conditions": "모든 n (의심스러움)",
                "concepts": ["소수", "다항식 값의 소수성"],
                "verification_method": "범위를 넓혀 소수가 아닌 항(반례)을 찾습니다.",
                "follow_up_questions": ["정수계수 다항식이 모든 n에서 소수만 낼 수 있을까?", "반례가 생기는 n에는 어떤 규칙이 있을까?"],
            }))
        g = nt.get("gcd_all") or 0
        if g > 1:
            cands.append((4, "nt", {
                "title": f"모든 항은 {g}의 배수",
                "statement": f"이 수열의 모든 항은 {g}로 나누어떨어진다.",
                "latex": rf"{g} \mid a_n",
                "check": {"expression": f"divides({g}, {term})", "start": start},
                "rationale": f"입력된 모든 항의 최대공약수가 {g}입니다.",
                "conditions": f"n ≥ {start}",
                "concepts": ["최대공약수", "약수와 배수", "모듈러 산술"],
                "verification_method": "다항식이라면 n을 나머지별로 나누어 모든 경우를 확인하면 증명됩니다.",
                "follow_up_questions": [f"{g}보다 큰 수로도 항상 나누어떨어지는 부분수열이 있을까?"],
            }))
        for mp in nt.get("mod_patterns", []):
            if mp["constant"] and not (g and g % mp["modulus"] == 0):
                r = mp["distinct_residues"][0]
                m = mp["modulus"]
                cands.append((4, "nt", {
                    "title": f"{m}(으)로 나눈 나머지는 항상 {r}",
                    "statement": f"모든 항을 {m}(으)로 나눈 나머지는 {r}이다.",
                    "latex": rf"a_n \equiv {r} \pmod{{{m}}}",
                    "check": {"expression": f"Mod({term}, {m}) == {r}", "start": start},
                    "rationale": f"입력된 모든 항에서 나머지가 {r}로 같았습니다.",
                    "conditions": f"n ≥ {start}",
                    "concepts": ["나머지 연산", "합동식"],
                    "verification_method": "n을 m으로 나눈 나머지별로 경우를 나눕니다.",
                    "follow_up_questions": [f"{m * 2}로 나누면 나머지는 어떻게 될까?"],
                }))
                break
        if nt.get("consecutive_coprime") and analysis.get("count", 0) >= 5:
            cands.append((5, "nt", {
                "title": "이웃한 두 항은 서로소",
                "statement": "연속한 두 항의 최대공약수는 항상 1이다.",
                "latex": r"\gcd(a_n, a_{n+1}) = 1",
                "check": {"expression": "gcd(a(n), a(n+1)) == 1", "start": start},
                "rationale": "입력 범위의 모든 이웃한 항의 최대공약수가 1이었습니다.",
                "conditions": f"n ≥ {start}",
                "concepts": ["최대공약수", "유클리드 호제법"],
                "verification_method": "gcd(a(n), a(n+1))을 계산합니다. 점화식이 있다면 유클리드 호제법으로 증명을 시도합니다.",
                "follow_up_questions": ["gcd(a(m), a(n))은 gcd(m, n)과 어떤 관계가 있을까?"],
            }))
        periodic = [mp for mp in nt.get("mod_patterns", []) if mp["period"] and 1 < mp["period"] <= 6 and not mp["constant"]]
        if periodic:
            mp = periodic[0]
            cands.append((6, "nt", {
                "title": f"{mp['modulus']}(으)로 나눈 나머지의 주기 {mp['period']}",
                "statement": f"각 항을 {mp['modulus']}(으)로 나눈 나머지는 주기 {mp['period']}로 반복된다.",
                "latex": rf"a_{{n+{mp['period']}}} \equiv a_n \pmod{{{mp['modulus']}}}",
                "check": {"expression": f"Mod(a(n+{mp['period']}) - a(n), {mp['modulus']}) == 0", "start": start},
                "rationale": f"나머지 열: {mp['residues'][:12]}",
                "conditions": f"n ≥ {start}",
                "concepts": ["나머지 연산", "주기성", "비둘기집 원리"],
                "verification_method": "범위를 넓혀 나머지 열이 계속 반복되는지 확인합니다.",
                "follow_up_questions": ["다른 수로 나누면 주기는 어떻게 달라질까? (피사노 주기)"],
            }))
    if recs:
        r = recs[0]
        cands.append((3, "rec", {
            "title": f"점화식: {r['kind']}",
            "statement": f"n ≥ {r['valid_from']}일 때 {r['expression']} 이 성립한다.",
            "latex": r["latex"],
            "check": {"expression": r["check_expression"], "start": r["valid_from"]},
            "rationale": r["note"],
            "conditions": f"n ≥ {r['valid_from']}",
            "concepts": ["점화식", "선형 점화식", "특성방정식"],
            "verification_method": "더 많은 항에서 점화식이 성립하는지 확인합니다.",
            "follow_up_questions": ["특성방정식을 풀면 일반항을 구할 수 있을까?", "초기항을 바꾸면 어떤 수열이 될까?"],
        }))
    # 그룹이 겹치지 않게 최대 3개
    cands.sort(key=lambda t: t[0])
    chosen, groups = [], set()
    for pr, grp, c in cands:
        if grp in groups and len(cands) > 3:
            continue
        chosen.append(c)
        groups.add(grp)
        if len(chosen) == 3:
            break
    if len(chosen) < 3:
        for pr, grp, c in cands:
            if c not in chosen:
                chosen.append(c)
            if len(chosen) == 3:
                break
    return chosen


def generate(analysis: dict | None, src: SequenceSource | None, topic: str | None = None, guidance: str = "") -> dict:
    warnings: list[str] = []
    mode = "ai"
    raw: list[dict] = []
    if settings.ai_enabled:
        payload = {
            "analysis": compact_analysis(analysis) if analysis else None,
            "topic": topic,
            "user_guidance": guidance,
        }
        user = (
            "다음은 수학 엔진의 분석 결과입니다. 이를 근거로 추측 3개를 JSON으로 만드세요.\n"
            + json.dumps(payload, ensure_ascii=False, default=str)
        )
        if analysis is None and topic:
            user += "\n수열 입력이 없으므로 a(n)을 쓰지 말고, n에 대한 식만으로 check.expression을 쓰세요."
        try:
            data = complete_json(GENERATOR_SYSTEM, user)
            raw = data.get("conjectures", []) if isinstance(data, dict) else data
            if not isinstance(raw, list) or not raw:
                raise AIResponseError("AI가 추측을 반환하지 않았습니다.")
        except (AIUnavailable, AIResponseError) as exc:
            warnings.append(f"{exc} 규칙 기반(오프라인) 생성기로 대신 만들었습니다.")
            mode = "offline"
    else:
        mode = "offline"
    if mode == "offline":
        if analysis is None:
            raise MathInputError("자연어 탐구 주제는 AI 연결(LLM_API_KEY)이 있어야 다룰 수 있습니다. 수열이나 정수 범위를 입력해 보세요.")
        raw = rule_based(analysis, src)
        if not settings.ai_enabled:
            warnings.append("AI 키가 설정되지 않아 엔진 분석 결과로 규칙 기반 추측을 만들었습니다.")
    conjectures = []
    for c in raw[:5]:
        conj = _norm(c, "ai" if mode == "ai" else "engine-rules")
        conj["precheck"] = precheck(conj, src)
        conjectures.append(conj)
    return {"mode": mode, "conjectures": conjectures, "warnings": warnings}


def validate_check(expression: str, src: SequenceSource | None) -> dict:
    """사용자가 수정한 추측식이 엔진 문법에 맞는지 확인 (실행은 하지 않음)."""
    st, _ = parse_with_source(expression, src)
    from app.mathematics.symbolic import statement_latex

    return {"ok": True, "latex": statement_latex(st)}
