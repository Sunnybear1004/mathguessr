"""점화식 후보 탐색.

1) 상수계수 선형 점화식  a(n) = c1·a(n-1) + … + cr·a(n-r) (+ c0)
2) 곱셈형 점화식        a(n) = q(n)·a(n-1),  q 는 n의 저차 다항식 (예: n!)
모든 후보는 '계수를 정하는 데 쓰지 않은 항'으로 따로 검증한다.
"""
from __future__ import annotations

import sympy as sp

from app.mathematics.symbolic import fmt, n, to_latex

MIN_EXTRA_CHECKS = 2


def _rec_latex(coeffs: list[sp.Rational], c0: sp.Rational) -> tuple[str, str]:
    parts_s, parts_l = [], []
    for idx, c in enumerate(coeffs, start=1):
        if c == 0:
            continue
        term_s = f"a(n-{idx})"
        term_l = f"a_{{n-{idx}}}"
        if c == 1:
            parts_s.append(term_s)
            parts_l.append(term_l)
        elif c == -1:
            parts_s.append(f"-{term_s}")
            parts_l.append(f"-{term_l}")
        else:
            parts_s.append(f"{c}*{term_s}")
            parts_l.append(f"{sp.latex(c)}\\,{term_l}")
    if c0 != 0:
        parts_s.append(str(c0))
        parts_l.append(sp.latex(c0))
    s = " + ".join(parts_s) or "0"
    l = " + ".join(parts_l) or "0"
    return s.replace("+ -", "- "), l.replace("+ -", "- ")


def find_linear_recurrences(start: int, values: list[sp.Rational], max_order: int = 4) -> list[dict]:
    out: list[dict] = []
    N = len(values)
    if all(v == 0 for v in values):
        return out
    for with_const in (False, True):
        for r in range(1, max_order + 1):
            unknowns = r + (1 if with_const else 0)
            if N - r < unknowns + MIN_EXTRA_CHECKS:
                break
            cs = sp.symbols(f"c1:{r + 1}")
            c0 = sp.Symbol("c0")
            eqs = []
            for t in range(r, r + unknowns):
                rhs = sum(cs[q] * values[t - 1 - q] for q in range(r)) + (c0 if with_const else 0)
                eqs.append(sp.Eq(values[t], rhs))
            syms = list(cs) + ([c0] if with_const else [])
            sol = sp.solve(eqs, syms, dict=True)
            if len(sol) != 1 or any(s not in sol[0] for s in syms):
                continue  # 해가 없거나 유일하지 않음
            coeffs = [sp.nsimplify(sol[0][c]) for c in cs]
            const = sp.nsimplify(sol[0][c0]) if with_const else sp.Integer(0)
            ok = True
            checked = 0
            for t in range(r + unknowns, N):
                pred = sum(coeffs[q] * values[t - 1 - q] for q in range(r)) + const
                if pred != values[t]:
                    ok = False
                    break
                checked += 1
            if not ok or checked < MIN_EXTRA_CHECKS:
                continue
            if coeffs[-1] == 0 and r > 1:
                continue  # 더 낮은 차수로 표현 가능
            if with_const and const == 0:
                break  # 상수항 없는 형태와 같음
            s, l = _rec_latex(coeffs, const)
            kind = "선형 점화식"
            if r == 1 and coeffs[0] == 1 and const != 0:
                kind = "등차수열 (공차 %s)" % fmt(const)
            elif r == 1 and const == 0:
                kind = "등비수열 (공비 %s)" % fmt(coeffs[0])
            out.append(
                {
                    "type": "linear",
                    "kind": kind,
                    "order": r,
                    "coefficients": [fmt(c) for c in coeffs],
                    "constant": fmt(const),
                    "expression": f"a(n) = {s}",
                    "check_expression": f"a(n) == {s}",
                    "latex": f"a_n = {l}",
                    "valid_from": start + r,
                    "fitted_terms": unknowns,
                    "verified_terms": checked,
                    "note": (
                        f"계수 {unknowns}개를 앞쪽 식 {unknowns}개로 정한 뒤, 나머지 {checked}개 항에서 성립함을 확인했습니다."
                    ),
                }
            )
            break  # 이 형태에서는 가장 낮은 차수만
    return out


def find_multiplicative(start: int, values: list[sp.Rational]) -> dict | None:
    """a(n)/a(n-1) 이 n의 0~2차 다항식인지 검사."""
    if any(v == 0 for v in values[:-1]) or len(values) < 6:
        return None
    ratios = [values[t] / values[t - 1] for t in range(1, len(values))]
    if all(r == ratios[0] for r in ratios):
        return None  # 등비수열은 선형 점화식에서 다룸
    idxs = [start + t for t in range(1, len(values))]
    for deg in (1, 2):
        if len(ratios) < deg + 1 + MIN_EXTRA_CHECKS:
            break
        pts = list(zip(idxs[: deg + 1], ratios[: deg + 1]))
        q = sp.expand(sp.interpolate(pts, n))
        if all(q.subs(n, x) == r for x, r in zip(idxs, ratios)):
            return {
                "type": "multiplicative",
                "kind": "곱셈형 점화식",
                "order": 1,
                "expression": f"a(n) = ({q})*a(n-1)",
                "check_expression": f"a(n) == ({q})*a(n-1)",
                "latex": f"a_n = \\left({to_latex(q)}\\right) a_{{n-1}}",
                "valid_from": start + 1,
                "fitted_terms": deg + 1,
                "verified_terms": len(ratios) - deg - 1,
                "note": f"연속한 두 항의 비 a(n)/a(n-1)이 n에 대한 {deg}차식 {q}과(와) 같습니다.",
            }
    return None
