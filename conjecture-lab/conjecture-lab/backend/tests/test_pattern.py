from fastapi.testclient import TestClient

from app.main import app
from app.mathematics.analyzer import analyze
from app.mathematics.sequence import build_source


def test_squares_degree_two_and_unique_note():
    r = analyze(build_source("terms", "1, 4, 9, 16, 25, 36"))
    assert r["finite_differences"]["degree_candidate"] == 2
    assert r["polynomial"]["found"]
    assert r["polynomial"]["expression"] == "n**2"
    assert r["polynomial"]["methods_agree"]
    assert r["partial_sum"]["expression"] == "n*(n + 1)*(2*n + 1)/6"
    assert r["limitations"]


def test_cubic_from_formula():
    r = analyze(build_source("formula", "n^3 - n", count=8))
    assert r["polynomial"]["degree"] == 3
    assert r["number_theory"]["gcd_all"] == 6


def test_fibonacci_recurrence_and_no_polynomial():
    r = analyze(build_source("recurrence", "a(n)=a(n-1)+a(n-2)", initial="1,1", count=15))
    assert r["polynomial"]["found"] is False
    assert r["recurrences"][0]["coefficients"] == ["1", "1"]
    assert r["number_theory"]["consecutive_coprime"]
    assert abs(r["growth"]["exponential_ratio"] - 1.618) < 0.05


def test_factorial_multiplicative():
    r = analyze(build_source("formula", "n!", count=10))
    assert any(rec["type"] == "multiplicative" for rec in r["recurrences"])


def test_geometric():
    r = analyze(build_source("terms", "3, 6, 12, 24, 48, 96"))
    assert "등비" in r["recurrences"][0]["kind"]


def test_range_primes():
    r = analyze(build_source("range", range_start=1, range_end=100))
    assert r["range_analysis"]["prime_count"] == 25
    assert r["range_analysis"]["twin_prime_count"] == 8


def test_api_end_to_end_offline():
    with TestClient(app) as c:
        h = c.get("/api/health").json()
        assert h["ai_enabled"] is False and "key" not in str(h).lower()
        inp = {"kind": "terms", "text": "1, 3, 5, 7, 9, 11, 13"}
        a = c.post("/api/pattern/analyze", json={"input": inp})
        assert a.status_code == 200
        g = c.post("/api/conjecture/generate", json={"input": inp}).json()
        assert g["mode"] == "offline" and 1 <= len(g["conjectures"]) <= 3
        for conj in g["conjectures"]:
            assert conj["precheck"]["status"] in ("PROVEN", "SUPPORTED", "REFUTED", "UNVERIFIED")
        conj = g["conjectures"][0]
        v = c.post("/api/conjecture/verify", json={"statement": conj["check"]["expression"], "input": inp, "start": 1, "end": 7}).json()
        e = c.post("/api/math/explain", json={"conjecture": conj, "verification": v, "input": inp})
        assert e.status_code == 200
        saved = c.post("/api/research", json={"title": "홀수 탐구", "input_data": inp, "analysis": a.json(), "conjectures": g["conjectures"], "verification": v, "explanation": e.json(), "status": v["status"]})
        assert saved.status_code == 201
        rid = saved.json()["id"]
        assert any(x["id"] == rid for x in c.get("/api/research", params={"q": "홀수"}).json())
        assert c.put(f"/api/research/{rid}", json={"notes": "메모"}).json()["notes"] == "메모"
        md = c.get(f"/api/research/{rid}/report")
        assert md.status_code == 200 and "# 홀수 탐구" in md.text
        assert c.delete(f"/api/research/{rid}").status_code == 204
        assert c.get(f"/api/research/{rid}").status_code == 404


def test_api_rejects_bad_input():
    with TestClient(app) as c:
        r = c.post("/api/pattern/analyze", json={"input": {"kind": "formula", "text": "__import__('os')"}})
        assert r.status_code == 422
        r = c.post("/api/conjecture/verify", json={"statement": "a(n) == 1", "start": 1, "end": 5})
        assert r.status_code == 422
        r = c.post("/api/conjecture/verify", json={"statement": "n == n", "start": 1, "end": 10**6})
        assert r.status_code == 422


def test_runaway_computation_is_killed(monkeypatch):
    from app.api import pattern as pattern_api

    monkeypatch.setattr(pattern_api, "ANALYZE_TIMEOUT", 3)
    with TestClient(app) as c:
        r = c.post("/api/pattern/analyze", json={"input": {"kind": "formula", "text": "2^(2^(n+30))", "count": 5}})
        assert r.status_code == 422
        assert "제한 시간" in r.json()["detail"]
