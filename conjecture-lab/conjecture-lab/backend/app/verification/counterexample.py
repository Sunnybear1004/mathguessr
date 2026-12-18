"""수치 검증과 반례 탐색.

모든 값은 SymPy 정확 산술(정수·유리수)로 계산한다. 부동소수 비교는 사용하지 않는다.
sum(…, k, 시작, n) 형태는 n이 커질 때 앞의 합을 재사용해 빠르게 계산한다.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import sympy as sp

from app.mathematics.symbolic import OutOfDataError, Statement, fmt, n, to_float


class _SumCache:
    def __init__(self) -> None:
        self.store: dict = {}

    def evaluate(self, node, depth: int = 0):
        is_sum = isinstance(node, sp.Sum)
        f = node.function
        var, lo, hi = node.limits[0]
        lo = numeric_eval(lo, self, depth + 1)
        hi = numeric_eval(hi, self, depth + 1)
        if not (lo.is_Integer and hi.is_Integer):
            raise ValueError("합/곱의 범위가 정수가 아닙니다.")
        lo, hi = int(lo), int(hi)
        if hi - lo > 200000:
            raise ValueError("합/곱의 항이 너무 많습니다.")
        key = (is_sum, f, var, lo)
        last_hi, acc = self.store.get(key, (lo - 1, sp.Integer(0 if is_sum else 1)))
        if hi < last_hi:
            last_hi, acc = lo - 1, sp.Integer(0 if is_sum else 1)
        for t in range(last_hi + 1, hi + 1):
            val = numeric_eval(f.subs(var, t), self, depth + 1)
            acc = acc + val if is_sum else acc * val
        self.store[key] = (max(hi, lo - 1), acc)
        return acc


def _replace_outer(e, cache: "_SumCache", depth: int):
    if isinstance(e, (sp.Sum, sp.Product)):
        return cache.evaluate(e, depth)
    if not e.args or not e.has(sp.Sum, sp.Product):
        return e
    return e.func(*[_replace_outer(a, cache, depth) for a in e.args])


def numeric_eval(expr, cache: "_SumCache", depth: int = 0):
    if depth > 6:
        raise ValueError("중첩이 너무 깊습니다.")
    if expr.has(sp.Sum, sp.Product):
        expr = _replace_outer(expr, cache, depth)
    if not expr.is_number:
        expr = expr.doit()
    if not expr.is_number:
        expr = sp.simplify(expr)
    return expr


def holds(lhs, op: str | None, rhs) -> bool:
    if op is None:
        if lhs in (sp.true, True):
            return True
        if lhs in (sp.false, False):
            return False
        return bool(lhs != 0)
    if op in ("==", "!="):
        d = lhs - rhs
        if d.is_Rational:
            eq = d == 0
        else:
            res = d.equals(0)
            if res is None:
                eq = abs(sp.N(d, 50)) < sp.Float("1e-40")
            else:
                eq = bool(res)
        return eq if op == "==" else not eq
    rel = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge}[op](lhs, rhs)
    return bool(rel)


@dataclass
class SearchResult:
    checked: int = 0
    passed: int = 0
    counterexamples: list = field(default_factory=list)
    undefined: list = field(default_factory=list)
    series: list = field(default_factory=list)
    last_checked: int | None = None
    stopped_reason: str | None = None
    elapsed: float = 0.0


def search(st: Statement, start: int, end: int, max_counterexamples: int, time_budget: float) -> SearchResult:
    res = SearchResult()
    cache = _SumCache()
    t0 = time.perf_counter()
    span = end - start + 1
    sample_every = max(1, span // 400)
    for v in range(start, end + 1):
        if time.perf_counter() - t0 > time_budget:
            res.stopped_reason = f"시간 제한({time_budget:g}초)에 도달해 n = {v - 1}까지만 검사했습니다."
            break
        try:
            lhs = numeric_eval(st.lhs.subs(n, v), cache)
            rhs = numeric_eval(st.rhs.subs(n, v), cache) if st.op else None
            if lhs.has(sp.zoo, sp.nan) or (rhs is not None and rhs.has(sp.zoo, sp.nan)):
                raise ZeroDivisionError
            ok = holds(lhs, st.op, rhs)
        except OutOfDataError as exc:
            res.stopped_reason = f"n = {v}에서 중단: {exc}"
            break
        except (ZeroDivisionError, TypeError) as exc:
            res.undefined.append({"n": v, "reason": "값이 정의되지 않음" if isinstance(exc, ZeroDivisionError) else "비교할 수 없음"})
            res.last_checked = v
            continue
        res.checked += 1
        res.last_checked = v
        if ok:
            res.passed += 1
        else:
            res.counterexamples.append({"n": v, "lhs": fmt(lhs), "rhs": fmt(rhs) if rhs is not None else None})
        if (v - start) % sample_every == 0 or not ok:
            res.series.append(
                {"n": v, "lhs": to_float(lhs), "rhs": to_float(rhs) if rhs is not None else None, "ok": ok}
            )
        if len(res.counterexamples) >= max_counterexamples:
            res.stopped_reason = f"반례 {max_counterexamples}개를 찾아 탐색을 멈췄습니다."
            break
    res.elapsed = round(time.perf_counter() - t0, 3)
    return res
