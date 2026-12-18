"""정수론 분석: 소수, 약수, 최대공약수·최소공배수, 나머지(모듈러) 패턴, 소수 간격."""
from __future__ import annotations

from math import gcd
from functools import reduce

import sympy as sp

MOD_RANGE = range(2, 13)
FACTOR_LIMIT = 10**15


def _min_period(seq: list[int]) -> int | None:
    L = len(seq)
    for p in range(1, L // 2 + 1):
        if all(seq[t] == seq[t + p] for t in range(L - p)):
            return p
    return None


def modular_patterns(start: int, ints: list[int]) -> list[dict]:
    out = []
    for m in MOD_RANGE:
        res = [v % m for v in ints]
        p = _min_period(res)
        distinct = sorted(set(res))
        entry = {
            "modulus": m,
            "residues": res[:40],
            "distinct_residues": distinct,
            "period": p,
            "constant": len(distinct) == 1,
            "missing_residues": [r for r in range(m) if r not in distinct],
        }
        out.append(entry)
    return out


def analyze_integer_sequence(start: int, values: list[sp.Rational]) -> dict | None:
    if not all(v.is_Integer for v in values):
        return None
    ints = [int(v) for v in values]
    primes = [(start + t, v) for t, v in enumerate(ints) if v > 1 and sp.isprime(v)]
    nonzero = [abs(v) for v in ints if v != 0]
    g_all = reduce(gcd, nonzero) if nonzero else 0
    consec = [gcd(ints[t], ints[t + 1]) for t in range(len(ints) - 1)]
    squares = [start + t for t, v in enumerate(ints) if v >= 0 and sp.integer_nthroot(v, 2)[1]]
    factorizations = []
    for t, v in enumerate(ints[:12]):
        if v == 0 or abs(v) > FACTOR_LIMIT:
            factorizations.append({"n": start + t, "value": str(v), "factors": None})
            continue
        f = sp.factorint(abs(v))
        factorizations.append(
            {
                "n": start + t,
                "value": str(v),
                "factors": {str(p): e for p, e in f.items()},
                "divisor_count": int(sp.divisor_count(abs(v))) if v else None,
                "latex": ("-" if v < 0 else "")
                + (r" \cdot ".join(f"{p}^{{{e}}}" if e > 1 else f"{p}" for p, e in f.items()) or "1"),
            }
        )
    mods = modular_patterns(start, ints)
    # 부분합
    partial = []
    s = 0
    for v in ints:
        s += v
        partial.append(s)
    return {
        "all_integer": True,
        "prime_terms": [{"n": a, "value": str(b)} for a, b in primes[:60]],
        "prime_count": len(primes),
        "all_prime": len(primes) == len(ints),
        "gcd_all": g_all,
        "consecutive_gcd": consec[:40],
        "consecutive_coprime": all(c == 1 for c in consec),
        "perfect_square_indices": squares[:60],
        "all_squares": len(squares) == len(ints),
        "parity": ["짝" if v % 2 == 0 else "홀" for v in ints[:40]],
        "mod_patterns": mods,
        "factorizations": factorizations,
        "partial_sums": [str(p) for p in partial],
        "strictly_increasing": all(ints[t] < ints[t + 1] for t in range(len(ints) - 1)),
    }


def analyze_range(a: int, b: int) -> dict:
    lo = max(a, 2)
    primes = list(sp.primerange(lo, b + 1)) if b >= 2 else []
    gaps = [primes[t + 1] - primes[t] for t in range(len(primes) - 1)]
    gap_hist: dict[int, int] = {}
    for g in gaps:
        gap_hist[g] = gap_hist.get(g, 0) + 1
    twins = [(p, p + 2) for p in primes if p + 2 <= b and sp.isprime(p + 2)]
    max_gap = max(gaps) if gaps else None
    max_gap_at = None
    if max_gap is not None:
        t = gaps.index(max_gap)
        max_gap_at = [primes[t], primes[t + 1]]
    mod4 = {r: sum(1 for p in primes if p % 4 == r) for r in range(4)}
    mod6 = {r: sum(1 for p in primes if p % 6 == r) for r in range(6)}
    total = b - a + 1
    # 구간을 10등분해 소수 개수 분포
    buckets = []
    step = max(1, total // 10)
    for s in range(a, b + 1, step):
        e = min(b, s + step - 1)
        buckets.append({"from": s, "to": e, "primes": sum(1 for p in primes if s <= p <= e)})
    import math

    estimate = None
    if b > 10:
        estimate = round(b / math.log(b) - (a / math.log(a) if a > 10 else 0), 1)
    return {
        "range": [a, b],
        "prime_count": len(primes),
        "primes": primes[:300],
        "primes_truncated": len(primes) > 300,
        "gaps": gaps[:500],
        "gap_histogram": {str(k): v for k, v in sorted(gap_hist.items())},
        "max_gap": max_gap,
        "max_gap_between": max_gap_at,
        "twin_prime_pairs": [list(t) for t in twins[:100]],
        "twin_prime_count": len(twins),
        "prime_mod4": {str(k): v for k, v in mod4.items()},
        "prime_mod6": {str(k): v for k, v in mod6.items()},
        "density_buckets": buckets,
        "pnt_estimate": estimate,
        "pnt_note": "소수 정리에 따른 근사 x/ln x 와 비교한 값입니다 (근사일 뿐 정확한 개수가 아닙니다)." if estimate else None,
    }
