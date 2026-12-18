"""수열 입력 해석과 수열 객체(SequenceSource).

지원 입력
- terms      : "1, 4, 9, 16, 25"
- formula    : "a(n) = n^2 + 1"  (시작 인덱스, 항 개수)
- recurrence : "a(n) = a(n-1) + a(n-2)" + 초기항 "1, 1"
- range      : 정수 구간 [start, end]
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Literal

import sympy as sp

from app.core.config import settings
from app.mathematics.symbolic import (
    MathInputError,
    OutOfDataError,
    n,
    parse_expression,
    to_latex,
)

InputKind = Literal["terms", "formula", "recurrence", "range"]

_PREV = re.compile(r"a\s*\(\s*n\s*-\s*(\d+)\s*\)")
_LHS = re.compile(r"^\s*a\s*\(\s*n\s*\)\s*=(?!=)")
MAX_ORDER = 10


def parse_terms(text: str) -> list[sp.Rational]:
    if text is None or not str(text).strip():
        raise MathInputError("수열의 항을 입력하세요. 예: 1, 4, 9, 16, 25")
    parts = [p for p in re.split(r"[,\s;]+", str(text).strip()) if p]
    if len(parts) > settings.max_terms:
        raise MathInputError(f"항이 너무 많습니다 (최대 {settings.max_terms}개).")
    out: list[sp.Rational] = []
    for p in parts:
        if not re.fullmatch(r"[+-]?(\d+(\.\d+)?|\d+/\d+)", p):
            raise MathInputError(f"'{p}'는 수가 아닙니다. 정수, 소수, 분수(3/4)만 입력할 수 있습니다.")
        if len(p) > 60:
            raise MathInputError("수가 너무 큽니다 (60자리 이하).")
        v = sp.Rational(p)
        out.append(v)
    if len(out) < 3:
        raise MathInputError("패턴을 찾으려면 최소 3개의 항이 필요합니다.")
    return out


def _strip_lhs(text: str) -> str:
    s = str(text or "").strip()
    return _LHS.sub("", s, count=1).strip()


@dataclass
class SequenceSource:
    """수열 a(n) 하나를 표현한다. term(n) 으로 임의의 항을 계산."""

    kind: InputKind
    start: int
    values: list[sp.Rational]
    rule: sp.Expr | None = None
    recurrence: sp.Expr | None = None
    order: int = 0
    prev_symbols: list[sp.Symbol] = field(default_factory=list)
    label: str = ""
    limit: int = 5000  # 계산할 수 있는 최대 항 인덱스 범위
    _fn: object = field(default=None, repr=False)

    # ---------------- 항 계산
    def term(self, idx: int) -> sp.Rational:
        pos = idx - self.start
        if pos < 0:
            raise OutOfDataError(f"a({idx})는 정의되지 않았습니다 (시작 인덱스 {self.start}).")
        if pos < len(self.values):
            return self.values[pos]
        if self.rule is not None:
            if pos > self.limit:
                raise OutOfDataError("계산 범위를 초과했습니다.")
            v = self.rule.subs(n, idx).doit()
            return v if v.is_Rational else sp.simplify(v)
        if self.recurrence is not None:
            if pos > self.limit:
                raise OutOfDataError("계산 범위를 초과했습니다.")
            while len(self.values) <= pos:
                cur = self.start + len(self.values)
                subs = {n: cur}
                for kk, sym in enumerate(self.prev_symbols, start=1):
                    subs[sym] = self.values[-kk]
                v = sp.simplify(self.recurrence.subs(subs))
                if not v.is_number:
                    raise MathInputError("점화식을 계산할 수 없습니다.")
                self.values.append(v)
            return self.values[pos]
        raise OutOfDataError(
            f"a({idx})는 입력한 데이터 범위(a({self.start})~a({self.start + len(self.values) - 1})) 밖입니다."
        )

    @property
    def end(self) -> int:
        return self.start + len(self.values) - 1

    def is_unbounded(self) -> bool:
        return self.rule is not None or self.recurrence is not None

    def describe(self) -> dict:
        d = {
            "kind": self.kind,
            "start": self.start,
            "label": self.label,
            "computable_beyond_input": self.is_unbounded(),
        }
        if self.rule is not None:
            d["rule"] = str(self.rule)
            d["rule_latex"] = to_latex(self.rule)
        if self.recurrence is not None:
            d["recurrence"] = str(self.recurrence)
            d["order"] = self.order
        return d

    def as_sympy_function(self):
        """명제 안의 a(...) 를 이 수열의 값으로 바꾸는 SymPy 함수 클래스."""
        if self._fn is not None:
            return self._fn
        src = self

        class a(sp.Function):  # noqa: N801
            @classmethod
            def eval(cls, arg):
                if arg.is_Integer:
                    return src.term(int(arg))

        self._fn = a
        return a


def build_source(
    kind: InputKind,
    text: str = "",
    start: int = 1,
    count: int = 15,
    initial: str = "",
    range_start: int = 1,
    range_end: int = 100,
) -> SequenceSource:
    if kind == "terms":
        vals = parse_terms(text)
        return SequenceSource("terms", start, vals, label=", ".join(str(v) for v in vals[:8]))

    if kind == "formula":
        if count < 3 or count > settings.max_terms:
            raise MathInputError(f"항 개수는 3~{settings.max_terms} 사이여야 합니다.")
        body = _strip_lhs(text)
        if re.search(r"\ba\s*\(", body):
            raise MathInputError("일반항 식에는 a(...)를 쓸 수 없습니다. 점화식이라면 '점화식' 입력을 사용하세요.")
        expr = parse_expression(body)
        free = expr.free_symbols - {n}
        if free:
            raise MathInputError(
                f"일반항에는 변수 n만 사용할 수 있습니다 (발견: {', '.join(map(str, free))})."
            )
        vals = []
        for idx in range(start, start + count):
            v = sp.simplify(expr.subs(n, idx).doit())
            if not v.is_number or v.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
                raise MathInputError(f"n = {idx}에서 값이 정의되지 않습니다.")
            vals.append(v)
        return SequenceSource("formula", start, vals, rule=expr, label=f"a(n) = {expr}")

    if kind == "recurrence":
        body = _strip_lhs(text)
        orders = [int(o) for o in _PREV.findall(body)]
        if not orders:
            raise MathInputError("점화식에는 a(n-1)처럼 이전 항이 포함되어야 합니다.")
        order = max(orders)
        if order > MAX_ORDER or min(orders) < 1:
            raise MathInputError(f"이전 항은 a(n-1)부터 a(n-{MAX_ORDER})까지 사용할 수 있습니다.")
        prev = [sp.Symbol(f"prev_{t}") for t in range(1, order + 1)]
        body2 = _PREV.sub(lambda mm: f"prev_{mm.group(1)}", body)
        if re.search(r"\ba\s*\(", body2):
            raise MathInputError("점화식에는 a(n-1), a(n-2)… 형태만 사용할 수 있습니다.")
        expr = parse_expression(body2, extra={s.name: s for s in prev})
        init = parse_terms_lenient(initial)
        if len(init) < order:
            raise MathInputError(f"{order}계 점화식에는 초기항이 최소 {order}개 필요합니다.")
        if count < len(init) or count > settings.max_terms:
            raise MathInputError(f"항 개수는 {len(init)}~{settings.max_terms} 사이여야 합니다.")
        src = SequenceSource(
            "recurrence", start, list(init), recurrence=expr, order=order, prev_symbols=prev,
            label=f"a(n) = {body} ; 초기항 {', '.join(map(str, init))}",
        )
        src.term(start + count - 1)
        return src

    if kind == "range":
        if range_end < range_start:
            raise MathInputError("끝 값은 시작 값보다 크거나 같아야 합니다.")
        if range_end - range_start + 1 > settings.max_range:
            raise MathInputError(f"정수 범위는 최대 {settings.max_range}개까지 분석할 수 있습니다.")
        if abs(range_start) > 10**9 or abs(range_end) > 10**9:
            raise MathInputError("범위 값은 ±10^9 이내여야 합니다.")
        vals = [sp.Integer(v) for v in range(range_start, range_end + 1)]
        return SequenceSource(
            "range", range_start, vals, rule=n, label=f"정수 {range_start}~{range_end}"
        )

    raise MathInputError(f"지원하지 않는 입력 방식입니다: {kind}")


def parse_terms_lenient(text: str) -> list[sp.Rational]:
    parts = [p for p in re.split(r"[,\s;]+", str(text or "").strip()) if p]
    if not parts:
        raise MathInputError("초기항을 입력하세요. 예: 1, 1")
    out = []
    for p in parts:
        if not re.fullmatch(r"[+-]?(\d+(\.\d+)?|\d+/\d+)", p):
            raise MathInputError(f"초기항 '{p}'는 수가 아닙니다.")
        out.append(sp.Rational(p))
    return out
