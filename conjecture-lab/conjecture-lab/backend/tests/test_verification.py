import pytest

from app.mathematics.sequence import build_source
from app.verification.evaluator import verify


@pytest.mark.parametrize(
    "stmt,start,end,status",
    [
        ("sum(2k-1, k, 1, n) == n^2", 1, 500, "PROVEN"),
        ("sum(k^3, k, 1, n) == (n(n+1)/2)^2", 1, 300, "PROVEN"),
        ("Mod(n^3 - n, 6) == 0", 1, 200, "PROVEN"),
        ("divides(3, n^3 + 2n)", 1, 200, "PROVEN"),
        ("isprime(n^2 + n + 41)", 0, 100, "REFUTED"),
        ("Mod(n^2, 4) == 1", 1, 20, "REFUTED"),
        ("nextprime(n) < 2n", 2, 1000, "SUPPORTED"),
        ("n! >= 2^(n-1)", 1, 100, "SUPPORTED"),
    ],
)
def test_statuses(stmt, start, end, status):
    r = verify(stmt, None, start, end)
    assert r["status"] == status, r["headline"]


def test_refuted_reports_first_counterexample():
    r = verify("isprime(n^2 + n + 41)", None, 0, 100)
    assert r["counterexamples"][0]["n"] == 40


def test_terms_input_never_proven_beyond_data():
    src = build_source("terms", "1, 4, 9, 16, 25")
    r = verify("a(n) == n^2", src, 1, 100)
    assert r["status"] == "SUPPORTED"
    assert r["checked"] == 5
    assert any("범위" in n for n in r["notes"])


def test_recurrence_closed_form_by_induction():
    src = build_source("recurrence", "a(n) = 2a(n-1) + 1", initial="1", count=10)
    r = verify("a(n) == 2^n - 1", src, 1, 100)
    assert r["status"] == "PROVEN"
    assert "귀납" in r["proof"]["method"]


def test_wrong_closed_form_refuted():
    src = build_source("recurrence", "a(n) = a(n-1) + a(n-2)", initial="1, 1", count=10)
    r = verify("a(n) == n^2 - n + 1", src, 1, 50)
    assert r["status"] == "REFUTED"


def test_supported_is_not_proven_for_fibonacci_gcd():
    src = build_source("recurrence", "a(n) = a(n-1) + a(n-2)", initial="1, 1", count=10)
    r = verify("gcd(a(n), a(n+1)) == 1", src, 1, 300)
    assert r["status"] == "SUPPORTED"
    assert any("증명이 아닙니다" in n for n in r["notes"])
