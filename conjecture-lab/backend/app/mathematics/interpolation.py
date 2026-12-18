"""다항식 보간: Lagrange 와 Newton 두 방법으로 독립 계산 후 교차 확인."""
from __future__ import annotations

import sympy as sp

from app.mathematics.symbolic import fmt, n, to_latex


def lagrange(points: list[tuple[int, sp.Rational]]) -> sp.Expr:
    total = sp.Integer(0)
    for a, (xa, ya) in enumerate(points):
        term = sp.Rational(ya)
        for b, (xb, _) in enumerate(points):
            if a != b:
                term *= (n - xb) / sp.Integer(xa - xb)
        total += term
    return sp.expand(total)


def newton_forward(start: int, values: list[sp.Rational]) -> tuple[sp.Expr, list[sp.Rational], str]:
    """등간격 Newton 전진차분 공식: a(n) = Σ Δ^j a(start) · C(n-start, j)."""
    coeffs = []
    row = list(values)
    while row:
        coeffs.append(row[0])
        row = [row[t + 1] - row[t] for t in range(len(row) - 1)]
    expr = sp.Integer(0)
    parts = []
    for jj, c in enumerate(coeffs):
        if c == 0:
            continue
        expr += c * sp.binomial(n - start, jj)
        shift = f"n-{start}" if start > 0 else (f"n+{-start}" if start < 0 else "n")
        coef = "" if c == 1 else ("-" if c == -1 else sp.latex(c))
        parts.append(f"{coef}\\binom{{{shift}}}{{{jj}}}")
    expr = sp.expand(sp.expand_func(expr))
    latex = " + ".join(parts) if parts else "0"
    return expr, coeffs, latex.replace("+ -", "- ")


def fit_polynomial(start: int, values: list[sp.Rational], degree: int | None) -> dict:
    N = len(values)
    if degree is None:
        # 일정한 차분이 없으면: 모든 점을 지나는 (N-1)차 다항식은 항상 존재 → 의미가 약함을 명시
        pts = [(start + t, values[t]) for t in range(N)]
        poly = lagrange(pts)
        return {
            "found": False,
            "expression": str(poly),
            "latex": to_latex(poly),
            "degree": int(sp.degree(poly, n)) if poly != 0 else 0,
            "points_used": N,
            "verified_on_extra": 0,
            "method": "Lagrange (전체 점)",
            "unique_note": (
                f"{N}개의 점은 항상 차수 {N - 1} 이하의 다항식 하나로 정확히 연결됩니다. "
                "이 식은 남는 항으로 검증되지 않았으므로 '규칙'이라고 보기 어렵습니다."
            ),
        }

    used = degree + 1
    pts = [(start + t, values[t]) for t in range(used)]
    p_lag = lagrange(pts)
    p_new, coeffs, newton_latex = newton_forward(start, values[:used])
    agree = sp.simplify(p_lag - p_new) == 0
    extra = 0
    mismatch = None
    for t in range(used, N):
        if p_lag.subs(n, start + t) == values[t]:
            extra += 1
        else:
            mismatch = {"n": start + t, "expected": fmt(values[t]), "polynomial": fmt(p_lag.subs(n, start + t))}
            break
    found = mismatch is None and extra >= 1
    factored = sp.factor(p_lag)
    return {
        "found": found,
        "expression": str(p_lag),
        "latex": to_latex(p_lag),
        "factored_latex": to_latex(factored) if factored != p_lag else None,
        "degree": degree,
        "points_used": used,
        "verified_on_extra": extra,
        "mismatch": mismatch,
        "methods_agree": bool(agree),
        "method": "Lagrange 보간 + Newton 전진차분 (교차 확인)",
        "newton": {"coefficients": [fmt(c) for c in coeffs], "latex": f"a(n) = {newton_latex}"},
        "unique_note": (
            f"앞의 {used}개 항으로 {degree}차 다항식을 만들고, 나머지 {extra}개 항에서 일치함을 확인했습니다. "
            f"차수가 {degree} 이하인 다항식으로는 이 식이 유일하지만, 입력하지 않은 항에서도 같은 규칙이 성립한다는 보장은 없습니다."
            if found
            else "다항식 후보가 남은 항과 일치하지 않거나 검증할 남는 항이 없습니다."
        ),
    }
