"""패턴 분석 총괄: 수열 → 차분·보간·점화식·정수론 결과와 요약/한계."""
from __future__ import annotations

import numpy as np
import sympy as sp
from scipy import stats

from app.mathematics.finite_difference import analyze_differences
from app.mathematics.interpolation import fit_polynomial
from app.mathematics.number_theory import analyze_integer_sequence, analyze_range
from app.mathematics.recurrence import find_linear_recurrences, find_multiplicative
from app.mathematics.sequence import SequenceSource
from app.mathematics.symbolic import fmt, k, n, to_float, to_latex


def estimate_growth(start: int, values: list[sp.Rational]) -> dict | None:
    """증가 속도 추정 (NumPy/SciPy 수치 회귀). 근사값이며 규칙 판정에는 쓰지 않는다."""
    fl = [to_float(v) for v in values]
    if len(fl) < 6 or any(f is None or f <= 0 for f in fl):
        return None
    xs = np.arange(start, start + len(fl), dtype=float)
    logs = np.log(np.array(fl))
    exp_fit = stats.linregress(xs, logs)
    out = {
        "exponential_ratio": round(float(np.exp(exp_fit.slope)), 6),
        "exponential_r2": round(float(exp_fit.rvalue**2), 6),
        "note": "log a(n)을 n에 대해 직선 회귀한 근사값입니다 (실수 근사, 증명 아님).",
    }
    if xs[0] > 0:
        pow_fit = stats.linregress(np.log(xs), logs)
        out["power_exponent"] = round(float(pow_fit.slope), 4)
        out["power_r2"] = round(float(pow_fit.rvalue**2), 6)
    out["best"] = (
        "exponential" if out["exponential_r2"] >= out.get("power_r2", 0) else "power"
    )
    return out


def analyze(src: SequenceSource, options: dict | None = None) -> dict:
    opts = {"differences": True, "interpolation": True, "recurrence": True, "number_theory": True}
    opts.update(options or {})
    values = src.values if src.kind != "recurrence" else src.values
    start = src.start
    result: dict = {
        "source": src.describe(),
        "terms": [{"n": start + t, "value": fmt(v), "float": to_float(v)} for t, v in enumerate(values)],
        "count": len(values),
        "all_integer": all(v.is_Integer for v in values),
        "summary": [],
        "limitations": [],
    }
    summary: list[str] = result["summary"]
    limits: list[str] = result["limitations"]

    if src.kind == "range":
        rng = analyze_range(start, start + len(values) - 1)
        result["range_analysis"] = rng
        summary.append(f"{rng['range'][0]}~{rng['range'][1]} 범위에 소수가 {rng['prime_count']}개 있습니다.")
        if rng["max_gap"]:
            summary.append(
                f"가장 큰 소수 간격은 {rng['max_gap']}이며 {rng['max_gap_between'][0]}과 {rng['max_gap_between'][1]} 사이입니다."
            )
        summary.append(f"쌍둥이 소수 쌍이 {rng['twin_prime_count']}개 있습니다.")
        m4 = rng["prime_mod4"]
        summary.append(f"홀수 소수를 4로 나눈 나머지: 1인 것 {m4['1']}개, 3인 것 {m4['3']}개.")
        limits.append("유한한 범위의 관찰입니다. 범위를 넓히면 다른 경향이 보일 수 있습니다.")
        return result

    if opts["differences"]:
        diff = analyze_differences(values)
        result["finite_differences"] = diff
    else:
        diff = {"degree_candidate": None}

    poly = None
    if opts["interpolation"]:
        poly = fit_polynomial(start, values, diff.get("degree_candidate"))
        result["polynomial"] = poly
        if poly["found"]:
            summary.append(f"일반항 후보: a(n) = {poly['expression']} ({poly['degree']}차 다항식).")
            # 부분합의 닫힌 형태 (CAS 계산)
            p_expr = sp.sympify(poly["expression"], locals={"n": n})
            S = sp.factor(sp.summation(p_expr.subs(n, k), (k, start, n)))
            result["partial_sum"] = {
                "expression": str(S),
                "latex": to_latex(S),
                "summand": str(p_expr.subs(n, k)),
                "note": "일반항 후보를 그대로 더해 CAS로 계산한 부분합입니다. 일반항 후보가 맞을 때에만 의미가 있습니다.",
            }
        elif diff.get("degree_candidate") is None:
            limits.append(poly["unique_note"])

    if opts["recurrence"]:
        recs = find_linear_recurrences(start, values)
        mult = find_multiplicative(start, values)
        if mult:
            recs.append(mult)
        result["recurrences"] = recs
        for r in recs[:2]:
            summary.append(f"{r['kind']}: {r['expression']} (추가 {r['verified_terms']}개 항에서 확인).")
        if not recs:
            limits.append("항의 개수가 부족하거나 간단한 점화식이 없어 점화식 후보를 찾지 못했습니다.")

    if all(v != 0 for v in values[:-1]):
        ratios = [values[t + 1] / values[t] for t in range(len(values) - 1)]
        result["ratios"] = [fmt(r) for r in ratios[:40]]
        fl = [to_float(r) for r in ratios]
        if len(fl) >= 5 and all(f is not None for f in fl[-3:]):
            result["ratio_trend"] = fl[-1]

    growth = estimate_growth(start, values)
    if growth:
        result["growth"] = growth

    if opts["number_theory"] and result["all_integer"]:
        nt = analyze_integer_sequence(start, values)
        result["number_theory"] = nt
        if nt["all_prime"]:
            summary.append("입력된 모든 항이 소수입니다.")
        elif nt["prime_count"]:
            summary.append(f"소수인 항이 {nt['prime_count']}개 있습니다.")
        if nt["gcd_all"] and nt["gcd_all"] > 1:
            summary.append(f"모든 항이 {nt['gcd_all']}의 배수입니다.")
        if nt["consecutive_coprime"]:
            summary.append("이웃한 두 항은 항상 서로소입니다.")
        if nt["all_squares"]:
            summary.append("모든 항이 완전제곱수입니다.")
        for mp in nt["mod_patterns"]:
            if mp["constant"] and mp["modulus"] > 1 and not (nt["gcd_all"] and nt["gcd_all"] % mp["modulus"] == 0):
                summary.append(f"모든 항을 {mp['modulus']}(으)로 나눈 나머지가 {mp['distinct_residues'][0]}입니다.")
                break
        periodic = [mp for mp in nt["mod_patterns"] if mp["period"] and 1 < mp["period"] <= 6 and not mp["constant"]]
        if periodic:
            mp = periodic[0]
            summary.append(
                f"{mp['modulus']}(으)로 나눈 나머지가 주기 {mp['period']}로 반복됩니다: {mp['residues'][: mp['period']]}"
            )
    elif not result["all_integer"]:
        limits.append("정수가 아닌 항이 있어 정수론 분석은 생략했습니다.")

    if not summary:
        summary.append("간단한 다항식·점화식 규칙을 찾지 못했습니다. 항을 더 입력하거나 다른 관점을 시도해 보세요.")
    limits.append(
        f"모든 결론은 입력된 {len(values)}개 항에서만 확인된 것입니다. 유한한 항은 무수히 많은 규칙과 일치할 수 있습니다."
    )
    return result
