import pytest
import sympy as sp

from app.mathematics.sequence import build_source
from app.mathematics.symbolic import MathInputError, parse_expression, parse_statement


def test_terms_parsing():
    src = build_source("terms", "1, 4, 9, 16, 25")
    assert [int(v) for v in src.values] == [1, 4, 9, 16, 25]


def test_fraction_and_decimal_terms():
    src = build_source("terms", "1/2 0.25 3")
    assert src.values == [sp.Rational(1, 2), sp.Rational(1, 4), 3]


def test_formula_with_lhs_and_implicit_multiplication():
    src = build_source("formula", "a(n) = 2n + 1", start=1, count=5)
    assert [int(v) for v in src.values] == [3, 5, 7, 9, 11]
    assert src.term(100) == 201


def test_recurrence_fibonacci_extends():
    src = build_source("recurrence", "a(n) = a(n-1) + a(n-2)", initial="1, 1", count=10)
    assert [int(v) for v in src.values[:10]] == [1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
    assert src.term(30) == 832040


def test_range():
    src = build_source("range", range_start=10, range_end=20)
    assert len(src.values) == 11


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "__import__('os').system('ls')",
        "n.__class__",
        "open('x')",
        "lambda: 1",
        "exec(1)",
        "n; 1",
        "[n for n in 1]",
        "n**n**n**n**n" + "+n" * 200,
    ],
)
def test_unsafe_or_invalid_expressions_rejected(bad):
    with pytest.raises(MathInputError):
        parse_expression(bad)


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(kind="terms", text=""),
        dict(kind="terms", text="1, 2"),
        dict(kind="terms", text="1, two, 3"),
        dict(kind="terms", text=", ".join(["1"] * 500)),
        dict(kind="formula", text="1/(n-3)", count=5),
        dict(kind="formula", text="n + y", count=5),
        dict(kind="recurrence", text="a(n) = a(n-1) + a(n-2)", initial="1"),
        dict(kind="range", range_start=1, range_end=10**7),
        dict(kind="range", range_start=10, range_end=1),
    ],
)
def test_input_errors(kwargs):
    with pytest.raises(MathInputError):
        build_source(**kwargs)


def test_statement_parsing():
    st = parse_statement("sum(2k-1, k, 1, n) == n^2")
    assert st.op == "=="
    st = parse_statement("isprime(n^2+n+41)")
    assert st.op is None
    st = parse_statement("n! >= 2^(n-1)")
    assert st.op == ">="
