"""엄밀한 판정(PROVEN)을 내릴 수 있는 경우만 처리하는 증명 도우미.

PROVEN 으로 표시하는 경우는 다음 세 가지뿐이다.
1) 기호 항등식: 양변을 n에 대한 식으로 계산해 차가 정확히 0 (CAS)
2) 모듈러 명제: 정수계수 다항식 P(n)을 m으로 나눈 나머지는 n mod m 에만 의존하므로
   n = 0, 1, …, m-1 을 모두 확인하면 모든 정수 n에 대해 증명된다 (완전 잉여계)
3) 점화식 수열의 닫힌 형태: 초기항 일치 + 점화식 대입 시 항등식 → 수학적 귀납법
그 밖의 모든 경우는 증명하지 않으며, AI가 쓴 증명도 PROVEN 근거로 쓰지 않는다.
"""
from __future__ import annotations

import sympy as sp

from app.mathematics.sequence import SequenceSource
from app.mathematics.symbolic import (
    Statement,
    divides,
    isprime,
    issquare,
    n,
    nextprime,
    nthprime,
    prevprime,
    primepi,
    to_latex,
)

_NON_SYMBOLIC = (isprime, issquare, divides, nextprime, prevprime, primepi, nthprime)
mm = sp.Symbol("m", integer=True)


def _safe_simplify(e):
    e = e.doit()
    try:
        return sp.simplify(sp.expand(sp.expand_func(e)))
    except Exception:  # pragma: no cover
        return e


def symbolic_identity(st: Statement) -> dict | None:
    if st.op != "==" or st.rhs is None:
        return None
    for f in _NON_SYMBOLIC:
        if st.lhs.has(f) or st.rhs.has(f):
            return None
    if st.lhs.has(sp.Mod, sp.floor, sp.ceiling) or st.rhs.has(sp.Mod, sp.floor, sp.ceiling):
        return None
    if (st.lhs.free_symbols | st.rhs.free_symbols) - {n}:
        return None
    left = _safe_simplify(st.lhs)
    right = _safe_simplify(st.rhs)
    if left.has(sp.Sum, sp.Product) or right.has(sp.Sum, sp.Product):
        return None  # 닫힌 형태를 구하지 못함
    diff = sp.simplify(left - right)
    if diff == 0:
        return {
            "method": "기호 계산(CAS) 항등식",
            "steps": [
                {"label": "좌변을 n에 대한 식으로 정리", "latex": to_latex(sp.factor(left))},
                {"label": "우변을 n에 대한 식으로 정리", "latex": to_latex(sp.factor(right))},
                {"label": "좌변 − 우변", "latex": "0"},
            ],
            "note": "양변을 SymPy로 정리하여 모든 n에 대해 같은 식임을 확인했습니다.",
        }
    return None


def _poly_mod_parts(expr):
    """Mod(P(n), m) 이면 (P, m) 반환."""
    if isinstance(expr, sp.Mod):
        P, m = expr.args
        if m.is_Integer and int(m) > 0 and P.is_polynomial(n):
            poly = sp.Poly(P, n)
            if all(c.is_Integer for c in poly.all_coeffs()):
                return P, int(m)
    return None


def modular_proof(st: Statement) -> dict | None:
    P = m = target = None
    if st.op == "==" and st.rhs is not None:
        for a, b in ((st.lhs, st.rhs), (st.rhs, st.lhs)):
            parts = _poly_mod_parts(a)
            if parts and b.is_Integer:
                (P, m), target = parts, int(b)
                break
    elif st.op is None and isinstance(st.lhs, divides):
        d, P0 = st.lhs.args
        if d.is_Integer and int(d) > 0 and P0.is_polynomial(n):
            if all(c.is_Integer for c in sp.Poly(P0, n).all_coeffs()):
                P, m, target = P0, int(d), 0
    if P is None or m > 10000:
        return None
    table = []
    for r in range(m):
        val = int(P.subs(n, r)) % m
        table.append({"residue": r, "value": val})
        if val != target % m:
            return {"refuted_residue": r, "value": val}
    return {
        "method": "완전 잉여계 검사 (모든 정수 n에 대한 증명)",
        "steps": [
            {
                "label": "핵심 성질",
                "latex": rf"n \equiv r \pmod{{{m}}} \Rightarrow {to_latex(P)} \equiv {to_latex(P.subs(n, sp.Symbol('r')))} \pmod{{{m}}}",
            },
            {
                "label": f"r = 0, 1, …, {m - 1} 을 모두 확인",
                "latex": ", ".join(f"r={t['residue']}:{t['value']}" for t in table[:24]) + (" …" if m > 24 else ""),
            },
            {"label": "결론", "latex": rf"{to_latex(P)} \equiv {target % m} \pmod{{{m}}}\ \text{{(모든 정수 }}n)"},
        ],
        "note": "정수계수 다항식의 값은 n을 m으로 나눈 나머지에만 의존하므로, 나머지 m가지를 모두 확인하면 증명이 완성됩니다.",
    }


def recurrence_induction(st: Statement, src: SequenceSource) -> dict | None:
    """src 가 점화식 수열이고 명제가 a(n) == f(n) 꼴일 때 귀납법으로 확인."""
    if src is None or src.recurrence is None or st.op != "==":
        return None
    a_fn = src.as_sympy_function()
    lhs, rhs = st.lhs, st.rhs
    target = None
    for p, q in ((lhs, rhs), (rhs, lhs)):
        if isinstance(p, a_fn) and p.args == (n,) and not q.has(a_fn):
            target = q
    if target is None or target.free_symbols - {n}:
        return None
    r = src.order
    base = []
    for t in range(r):
        idx = src.start + t
        fv = sp.simplify(target.subs(n, idx))
        ok = fv == src.values[t]
        base.append({"n": idx, "formula": str(fv), "actual": str(src.values[t]), "ok": bool(ok)})
        if not ok:
            return None
    subs = {sym: target.subs(n, n - kk) for kk, sym in enumerate(src.prev_symbols, start=1)}
    step = sp.simplify(src.recurrence.subs(subs) - target)
    if step != 0:
        step2 = sp.simplify(sp.expand_func(sp.expand(src.recurrence.subs(subs) - target)))
        if step2 != 0:
            return None
    return {
        "method": "수학적 귀납법 (점화식)",
        "steps": [
            {"label": "기저 단계", "latex": ", ".join(f"a({b['n']}) = {b['actual']}" for b in base)},
            {"label": "귀납 가정", "latex": rf"a(n-j) = {to_latex(target.subs(n, n - sp.Symbol('j')))}\ (1 \le j \le {r})"},
            {
                "label": "점화식에 대입",
                "latex": rf"{to_latex(src.recurrence.subs(subs))} = {to_latex(sp.simplify(target))}",
            },
        ],
        "note": f"초기항 {r}개가 일치하고, 점화식에 대입한 결과가 닫힌 형태와 항등적으로 같으므로 (강한) 귀납법에 의해 모든 n에서 성립합니다.",
    }


def sum_induction_steps(st: Statement) -> dict | None:
    """sum(f(k), k, s, n) == F(n) 꼴에 대한 귀납법 증명 단계를 엔진으로 계산 (설명용)."""
    if st.op != "==" or st.rhs is None:
        return None
    for S, F in ((st.lhs, st.rhs), (st.rhs, st.lhs)):
        if isinstance(S, sp.Sum) and not F.has(sp.Sum):
            f, (var, lo, hi) = S.function, S.limits[0]
            if hi != n or lo.free_symbols or F.free_symbols - {n}:
                continue
            base_l = sp.simplify(f.subs(var, lo))
            base_r = sp.simplify(F.subs(n, lo))
            if base_l != base_r:
                return None
            step_expr = F.subs(n, mm) + f.subs(var, mm + 1)
            fl = to_latex(f)
            if isinstance(f, sp.Add):
                fl = rf"\left({fl}\right)"
            nxt = to_latex(f.subs(var, mm + 1))
            if isinstance(f.subs(var, mm + 1), sp.Add):
                nxt = rf"\left({nxt}\right)"
            target = F.subs(n, mm + 1)
            if sp.simplify(step_expr - target) != 0:
                return None
            return {
                "method": "수학적 귀납법",
                "engine_checked": True,
                "steps": [
                    {
                        "label": f"기저 단계 (n = {lo})",
                        "latex": rf"\text{{좌변}} = {to_latex(base_l)},\quad \text{{우변}} = {to_latex(base_r)}",
                        "justification": "두 값이 같으므로 n = 시작값에서 성립합니다.",
                    },
                    {
                        "label": "귀납 가정",
                        "latex": rf"\sum_{{{var}={lo}}}^{{m}} {fl} = {to_latex(F.subs(n, mm))}",
                        "justification": "어떤 m에서 명제가 성립한다고 가정합니다.",
                    },
                    {
                        "label": "다음 항 더하기",
                        "latex": rf"\sum_{{{var}={lo}}}^{{m+1}} {fl} = {to_latex(F.subs(n, mm))} + {nxt}",
                        "justification": "합에 (m+1)번째 항을 더하고 귀납 가정을 사용합니다.",
                    },
                    {
                        "label": "정리",
                        "latex": rf"= {to_latex(sp.factor(step_expr))} = {to_latex(target)}",
                        "justification": "식을 정리하면 n = m+1일 때의 우변과 같습니다 (엔진이 확인).",
                    },
                ],
                "conclusion": f"수학적 귀납법에 의해 n ≥ {lo}인 모든 정수 n에 대해 성립합니다.",
            }
    return None
