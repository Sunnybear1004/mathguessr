from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Research
from app.database.schemas import ResearchCreate, ResearchOut, ResearchSummary, ResearchUpdate

router = APIRouter(prefix="/api/research", tags=["research"])

STATUS_KO = {
    "PROVEN": "PROVEN — 엄밀한 증명 확인",
    "SUPPORTED": "SUPPORTED — 지정 범위에서 성립 (증명 아님)",
    "REFUTED": "REFUTED — 반례 발견",
    "UNVERIFIED": "UNVERIFIED — 검증되지 않음",
}


def _get(db: Session, rid: int) -> Research:
    obj = db.get(Research, rid)
    if obj is None:
        raise HTTPException(404, "탐구 기록을 찾을 수 없습니다.")
    return obj


@router.post("", response_model=ResearchOut, status_code=201)
def create(body: ResearchCreate, db: Session = Depends(get_db)):
    obj = Research(**body.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.get("", response_model=list[ResearchSummary])
def list_research(q: str = Query("", max_length=100), db: Session = Depends(get_db)):
    stmt = select(Research).order_by(Research.updated_at.desc())
    if q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Research.title.ilike(like), Research.notes.ilike(like)))
    return db.scalars(stmt.limit(200)).all()


@router.get("/{rid}", response_model=ResearchOut)
def get_one(rid: int, db: Session = Depends(get_db)):
    return _get(db, rid)


@router.put("/{rid}", response_model=ResearchOut)
def update(rid: int, body: ResearchUpdate, db: Session = Depends(get_db)):
    obj = _get(db, rid)
    for key, val in body.model_dump(exclude_unset=True).items():
        setattr(obj, key, val)
    db.commit()
    db.refresh(obj)
    return obj


@router.delete("/{rid}", status_code=204)
def delete(rid: int, db: Session = Depends(get_db)):
    obj = _get(db, rid)
    db.delete(obj)
    db.commit()


def to_markdown(r: Research) -> str:
    L = [f"# {r.title}", "", f"- 생성: {r.created_at:%Y-%m-%d %H:%M}", f"- 상태: {STATUS_KO.get(r.status, r.status)}", ""]
    inp = r.input_data or {}
    L += ["## 1. 입력 데이터", "", f"- 방식: {inp.get('kind', '-')}", f"- 내용: `{inp.get('text') or inp.get('range_start', '')}`"]
    if inp.get("initial"):
        L.append(f"- 초기항: `{inp['initial']}`")
    a = r.analysis or {}
    if a:
        L += ["", "## 2. 패턴 분석 (수학 엔진)", ""]
        terms = ", ".join(t["value"] for t in a.get("terms", [])[:20])
        if terms:
            L.append(f"항: {terms}")
            L.append("")
        L += [f"- {s}" for s in a.get("summary", [])]
        if a.get("limitations"):
            L += ["", "**한계**", ""] + [f"- {s}" for s in a["limitations"]]
    conjs = r.conjectures or []
    if conjs:
        L += ["", "## 3. 생성된 추측", ""]
        for idx, c in enumerate(conjs, 1):
            mark = " ★ 선택" if c.get("id") == r.selected_conjecture_id else ""
            pre = (c.get("precheck") or {}).get("status", "UNVERIFIED")
            L += [
                f"### 추측 {idx}. {c.get('title')}{mark}",
                "",
                c.get("statement", ""),
                "",
                f"$$ {c.get('latex', '')} $$",
                "",
                f"- 검증식: `{(c.get('check') or {}).get('expression', '')}`",
                f"- 예비 검증: {pre}",
                f"- 근거: {c.get('rationale', '')}",
                f"- 독창성: {'알려진 결과 — ' + c.get('known_as', '') if c.get('novelty') == 'known' else '미확인'}",
                "",
            ]
    v = r.verification
    if v:
        L += ["## 4. 검증 결과", "", f"- 명제: $ {v.get('statement_latex', '')} $", f"- 상태: **{STATUS_KO.get(v.get('status'), v.get('status'))}**", f"- {v.get('headline', '')}"]
        rng = v.get("range") or {}
        L.append(f"- 범위: n = {rng.get('start')} ~ {rng.get('last_checked')} (검사 {v.get('checked')}개)")
        for ce in (v.get("counterexamples") or [])[:10]:
            L.append(f"  - 반례 n = {ce['n']}: 좌변 {ce['lhs']}, 우변 {ce.get('rhs')}")
        for nt in v.get("notes") or []:
            L.append(f"- 참고: {nt}")
        if v.get("proof"):
            L += ["", f"**엔진 증명 — {v['proof']['method']}**", ""]
            for st in v["proof"].get("steps", []):
                L.append(f"- {st['label']}: $ {st['latex']} $")
        L.append("")
    e = r.explanation
    if e:
        L += ["## 5. 수학적 원리", "", e.get("definition", ""), ""]
        if e.get("origin"):
            L += [f"**만들어진 이유** — {e['origin']}", ""]
        if e.get("concepts"):
            L += ["**사용된 개념**", ""] + [f"- {c.get('name')}: {c.get('description', '')}" for c in e["concepts"]] + [""]
        for d in e.get("derivation") or []:
            L += [f"- {d.get('title')}: $ {d.get('latex', '')} $ — {d.get('explanation', '')}"]
        ep = e.get("engine_proof")
        if ep:
            L += ["", f"**증명 (엔진 확인) — {ep.get('method')}**", ""]
            for st in ep.get("steps", []):
                L.append(f"1. {st.get('label')}: $ {st.get('latex')} $ {st.get('justification', '')}")
            if ep.get("conclusion"):
                L.append(f"\n{ep['conclusion']}")
        pr = e.get("proof")
        if pr:
            tag = {"ai_draft": "AI 작성 초안 — 검토 필요", "refuted": "반례", "not_available": "자동 증명 불가"}.get(pr.get("status"), "")
            L += ["", f"**증명 ({tag}) — {pr.get('method', '')}**", ""]
            for st in pr.get("steps") or []:
                flag = " (불확실)" if st.get("uncertain") else ""
                L.append(f"1. $ {st.get('latex', '')} $ — {st.get('justification', '')}{flag}")
            if pr.get("conclusion"):
                L.append(f"\n{pr['conclusion']}")
        if e.get("extensions"):
            L += ["", "**추가 탐구 질문**", ""] + [f"- {q}" for q in e["extensions"]]
        L.append("")
    if r.notes:
        L += ["## 6. 메모", "", r.notes, ""]
    L += ["---", "CONJECTURE LAB — Discover. Conjecture. Verify. Understand.", "수치 실험(SUPPORTED)은 증명이 아닙니다. AI가 작성한 증명은 검토가 필요한 초안입니다."]
    return "\n".join(L)


@router.get("/{rid}/report", response_class=PlainTextResponse)
def report(rid: int, db: Session = Depends(get_db)):
    r = _get(db, rid)
    return PlainTextResponse(
        to_markdown(r),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="research-{rid}.md"'},
    )
