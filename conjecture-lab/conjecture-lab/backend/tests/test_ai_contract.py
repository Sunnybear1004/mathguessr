"""AI 응답을 흉내 내어, AI가 무엇을 주장하든 상태는 엔진이 정한다는 원칙을 확인한다."""
from types import SimpleNamespace

from app.ai import explainer, generator
from app.mathematics.analyzer import analyze
from app.mathematics.sequence import build_source

FAKE_SETTINGS = SimpleNamespace(ai_enabled=True, llm_timeout=5)


def test_ai_claims_are_rechecked_by_engine(monkeypatch):
    fake = {
        "conjectures": [
            {"title": "거짓 추측", "statement": "모두 소수", "latex": "", "check": {"expression": "isprime(n^2+n+41)", "start": 0},
             "novelty": "new-discovery!", "status": "PROVEN"},
            {"title": "참 추측", "statement": "", "latex": "", "check": {"expression": "sum(2k-1,k,1,n) == n^2", "start": 1}},
            {"title": "문법 오류", "statement": "", "latex": "", "check": {"expression": "import os"}},
        ]
    }
    monkeypatch.setattr(generator, "settings", FAKE_SETTINGS)
    monkeypatch.setattr(generator, "complete_json", lambda *a, **k: fake)
    src = build_source("terms", "1, 3, 5, 7, 9")
    out = generator.generate(analyze(src), src)
    assert out["mode"] == "ai"
    c1, c2, c3 = out["conjectures"]
    assert c1["precheck"]["status"] == "REFUTED"  # AI의 "PROVEN" 주장은 무시됨
    assert c1["novelty"] == "unverified"  # 허용되지 않은 값은 '미확인'으로
    assert c2["precheck"]["status"] == "PROVEN"
    assert c3["precheck"]["status"] == "UNVERIFIED" and c3["precheck"]["error"]


def test_ai_proof_is_always_marked_draft(monkeypatch):
    monkeypatch.setattr(explainer, "settings", FAKE_SETTINGS)
    monkeypatch.setattr(
        explainer, "complete_json",
        lambda *a, **k: {"definition": "d", "proof": {"method": "귀납법", "steps": [], "status": "complete"}},
    )
    conj = {"id": "x", "check": {"expression": "sum(2k-1,k,1,n) == n^2", "start": 1}}
    out = explainer.explain(conj, None, None, None)
    assert out["proof"]["status"] == "ai_draft"
    assert out["engine_proof"] and out["engine_proof"]["engine_checked"]
