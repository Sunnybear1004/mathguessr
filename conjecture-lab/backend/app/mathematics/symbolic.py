"""안전한 수식 파서와 수학 함수 정의.

사용자 입력은 절대 그대로 eval 하지 않는다.
1) 허용된 문자만 있는지 검사하고
2) 등장하는 모든 식별자가 허용 목록(화이트리스트)에 있는지 검사한 뒤
3) 내장 함수가 제거된 네임스페이스에서 SymPy 파서로만 해석한다.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

import sympy as sp
from sympy.parsing.sympy_parser import (
    auto_number,
    convert_xor,
    factorial_notation,
    implicit_multiplication,
    parse_expr,
)

from app.core.config import settings


class MathInputError(ValueError):
    """사용자에게 그대로 보여줄 수 있는 입력 오류."""


class OutOfDataError(ValueError):
    """입력된 데이터 범위를 벗어난 항을 요청함."""


# ---------------------------------------------------------------- 기호
n, k, m, i, j, x = sp.symbols("n k m i j x", integer=True)
SYMBOLS: dict[str, sp.Symbol] = {"n": n, "k": k, "m": m, "i": i, "j": j, "x": x}


# ---------------------------------------------------------------- 사용자 정의 함수
def _int_arg(v: sp.Expr) -> int | None:
    if v.is_Integer:
        return int(v)
    if v.is_Rational and v.q == 1:
        return int(v.p)
    return None


class isprime(sp.Function):  # noqa: N801 - 사용자 표기 그대로
    """소수이면 1, 아니면 0."""

    @classmethod
    def eval(cls, a):
        v = _int_arg(a)
        if v is not None:
            return sp.Integer(1 if sp.isprime(v) else 0)
        if a.is_number:
            return sp.Integer(0)


class issquare(sp.Function):  # noqa: N801
    """완전제곱수이면 1, 아니면 0."""

    @classmethod
    def eval(cls, a):
        v = _int_arg(a)
        if v is not None:
            if v < 0:
                return sp.Integer(0)
            r = sp.integer_nthroot(v, 2)
            return sp.Integer(1 if r[1] else 0)
        if a.is_number:
            return sp.Integer(0)


class divides(sp.Function):  # noqa: N801
    """divides(d, a): d 가 a 를 나누면 1, 아니면 0."""

    @classmethod
    def eval(cls, d, a):
        dv, av = _int_arg(d), _int_arg(a)
        if dv is not None and av is not None:
            if dv == 0:
                return sp.Integer(1 if av == 0 else 0)
            return sp.Integer(1 if av % dv == 0 else 0)


class nextprime(sp.Function):  # noqa: N801
    @classmethod
    def eval(cls, a):
        v = _int_arg(a)
        if v is not None:
            return sp.Integer(sp.nextprime(v))


class prevprime(sp.Function):  # noqa: N801
    @classmethod
    def eval(cls, a):
        v = _int_arg(a)
        if v is not None and v > 2:
            return sp.Integer(sp.prevprime(v))


class primepi(sp.Function):  # noqa: N801
    @classmethod
    def eval(cls, a):
        v = _int_arg(a)
        if v is not None:
            return sp.Integer(int(sp.primepi(v)))


class nthprime(sp.Function):  # noqa: N801
    @classmethod
    def eval(cls, a):
        v = _int_arg(a)
        if v is not None and v >= 1:
            return sp.Integer(sp.prime(v))


def _sum(expr, var, lo, hi):
    if not isinstance(var, sp.Symbol):
        raise MathInputError("sum(식, 변수, 시작, 끝) 형식에서 두 번째 인자는 변수여야 합니다.")
    return sp.Sum(expr, (var, lo, hi))


def _prod(expr, var, lo, hi):
    if not isinstance(var, sp.Symbol):
        raise MathInputError("prod(식, 변수, 시작, 끝) 형식에서 두 번째 인자는 변수여야 합니다.")
    return sp.Product(expr, (var, lo, hi))


FUNCTIONS: dict[str, Callable] = {
    "sqrt": sp.sqrt,
    "factorial": sp.factorial,
    "binomial": sp.binomial,
    "C": sp.binomial,
    "floor": sp.floor,
    "ceiling": sp.ceiling,
    "ceil": sp.ceiling,
    "abs": sp.Abs,
    "Abs": sp.Abs,
    "mod": sp.Mod,
    "Mod": sp.Mod,
    "gcd": sp.gcd,
    "lcm": sp.lcm,
    "fib": sp.fibonacci,
    "fibonacci": sp.fibonacci,
    "lucas": sp.lucas,
    "log": sp.log,
    "exp": sp.exp,
    "phi": sp.totient,
    "totient": sp.totient,
    "sigma": sp.divisor_sigma,
    "tau": sp.divisor_count,
    "min": sp.Min,
    "max": sp.Max,
    "sum": _sum,
    "prod": _prod,
    "isprime": isprime,
    "issquare": issquare,
    "divides": divides,
    "nextprime": nextprime,
    "prevprime": prevprime,
    "primepi": primepi,
    "prime": nthprime,
}
CONSTANTS = {"pi": sp.pi, "E": sp.E}

# 화면에 보여줄 도움말 (프론트엔드가 /api/pattern/syntax 로 가져간다)
SYNTAX_HELP = {
    "variables": sorted(SYMBOLS),
    "functions": sorted(FUNCTIONS),
    "constants": sorted(CONSTANTS),
    "sequence_reference": "a(n), a(n-1), a(k) — 입력한 수열의 항",
    "relations": ["==", "!=", "<", "<=", ">", ">="],
    "examples": [
        "sum(2k-1, k, 1, n) == n^2",
        "Mod(n^3 - n, 6) == 0",
        "isprime(n^2 + n + 41)",
        "a(n) == a(n-1) + a(n-2)",
        "gcd(a(n), a(n+1)) == 1",
    ],
}

_ALLOWED_CHARS = re.compile(r"^[0-9A-Za-z_+\-*/^%().,!<>=\s]*$")
_IDENT = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
_TRANSFORMS = (auto_number, factorial_notation, convert_xor, implicit_multiplication)
_GLOBALS = {
    "__builtins__": {},
    "Integer": sp.Integer,
    "Float": sp.Float,
    "Rational": sp.Rational,
    "Symbol": sp.Symbol,
    "factorial": sp.factorial,
}


def _check_text(text: str, extra_names: set[str]) -> str:
    if text is None or not str(text).strip():
        raise MathInputError("식이 비어 있습니다.")
    s = str(text).strip().replace("×", "*").replace("·", "*").replace("−", "-")
    if len(s) > settings.max_expression_length:
        raise MathInputError(f"식이 너무 깁니다 (최대 {settings.max_expression_length}자).")
    if not _ALLOWED_CHARS.match(s):
        bad = sorted({c for c in s if not _ALLOWED_CHARS.match(c)})
        raise MathInputError(f"허용되지 않는 문자가 있습니다: {' '.join(bad)}")
    if "__" in s:
        raise MathInputError("허용되지 않는 표현입니다.")
    if re.search(r"(?<!\d)\.|\.(?!\d)", s):
        raise MathInputError("점(.)은 소수 표기(예: 0.5)에만 사용할 수 있습니다.")
    if "**" in s:
        s = s.replace("**", "^")
    allowed = set(SYMBOLS) | set(FUNCTIONS) | set(CONSTANTS) | extra_names
    for name in _IDENT.findall(s):
        if name not in allowed:
            raise MathInputError(
                f"알 수 없는 이름 '{name}' — 사용할 수 있는 함수: "
                + ", ".join(sorted(FUNCTIONS))
            )
    if s.count("(") != s.count(")"):
        raise MathInputError("괄호의 짝이 맞지 않습니다.")
    return s


def parse_expression(text: str, extra: dict[str, object] | None = None) -> sp.Expr:
    """하나의 수식(관계 연산자 없음)을 안전하게 SymPy 식으로 변환."""
    extra = extra or {}
    s = _check_text(text, set(extra))
    if re.search(r"(==|!=|<=|>=|<|>|(?<![<>!=])=(?!=))", s):
        raise MathInputError("이 입력란에는 등호나 부등호 없이 식만 입력하세요.")
    local = {**SYMBOLS, **FUNCTIONS, **CONSTANTS, **extra}
    try:
        expr = parse_expr(s, local_dict=local, global_dict=dict(_GLOBALS), transformations=_TRANSFORMS, evaluate=True)
    except MathInputError:
        raise
    except (SyntaxError, TypeError, ValueError, AttributeError, sp.SympifyError) as exc:
        raise MathInputError(f"식을 해석할 수 없습니다: {text}") from exc
    except Exception as exc:  # 파서 내부 오류도 사용자 오류로 감싼다
        raise MathInputError(f"식을 해석할 수 없습니다: {text}") from exc
    if not isinstance(expr, sp.Basic):
        expr = sp.sympify(expr)
    if isinstance(expr, (sp.logic.boolalg.Boolean)) and not isinstance(expr, sp.Expr):
        raise MathInputError("식이 아닌 논리값으로 해석되었습니다.")
    return expr


_REL_OPS = ["==", "!=", "<=", ">=", "<", ">", "="]


@dataclass
class Statement:
    lhs: sp.Expr
    op: str | None  # None 이면 '참(0이 아님)이어야 하는 술어'
    rhs: sp.Expr | None
    text: str


def split_relation(text: str) -> tuple[str, str | None, str | None]:
    depth = 0
    s = text
    idx = 0
    while idx < len(s):
        c = s[idx]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif depth == 0:
            for op in _REL_OPS:
                if s.startswith(op, idx):
                    # '!' 단독(계승)과 '!=' 구분
                    return s[:idx], ("==" if op == "=" else op), s[idx + len(op):]
        idx += 1
    return s, None, None


def parse_statement(text: str, extra: dict[str, object] | None = None) -> Statement:
    """'좌변 관계 우변' 또는 술어 하나를 해석."""
    if text is None or not str(text).strip():
        raise MathInputError("검증할 명제가 비어 있습니다.")
    left, op, right = split_relation(str(text).strip())
    if op is not None and (not left.strip() or not right or not right.strip()):
        raise MathInputError("관계식의 좌변과 우변을 모두 입력하세요.")
    if right is not None and any(o in right for o in ("==", "<=", ">=")):
        raise MathInputError("관계 연산자는 하나만 사용할 수 있습니다.")
    lhs = parse_expression(left, extra)
    rhs = parse_expression(right, extra) if op else None
    return Statement(lhs=lhs, op=op, rhs=rhs, text=str(text).strip())


def to_latex(expr: sp.Expr | None) -> str:
    if expr is None:
        return ""
    try:
        return sp.latex(expr)
    except Exception:  # pragma: no cover
        return str(expr)


def statement_latex(st: Statement) -> str:
    sym = {"==": "=", "!=": r"\neq", "<": "<", "<=": r"\le", ">": ">", ">=": r"\ge"}
    if st.op is None:
        return to_latex(st.lhs)
    return f"{to_latex(st.lhs)} {sym[st.op]} {to_latex(st.rhs)}"


def fmt(v: sp.Expr) -> str:
    """정확한 값을 문자열로 (정수/유리수 우선)."""
    try:
        if v.is_Integer or v.is_Rational:
            return str(v)
    except AttributeError:
        return str(v)
    return str(sp.nsimplify(v)) if v.is_number else str(v)


def to_float(v) -> float | None:
    try:
        f = float(sp.N(v, 20))
    except (TypeError, ValueError):
        return None
    if f != f or f in (float("inf"), float("-inf")):
        return None
    return f
