import { ArrowRight, Check, HelpCircle, Pencil, RotateCcw, Sparkles, X } from 'lucide-react'
import { useState } from 'react'
import { api, errorMessage } from '../../services/api'
import type { Conjecture, SequenceInput } from '../../types'
import { MathRenderer, MathText } from '../common/MathRenderer'
import { Button, Chip, ErrorBox, StatusBadge, inputCls } from '../common/ui'

interface Props {
  conjecture: Conjecture
  index: number
  selected: boolean
  input: SequenceInput | null
  onSelect: () => void
  onChange: (c: Conjecture) => void
  onAsk?: (q: string) => void
}

export function ConjectureCard({ conjecture: c, index, selected, input, onSelect, onChange, onAsk }: Props) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState({ title: c.title, statement: c.statement, expression: c.check.expression, start: c.check.start })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const pre = c.precheck

  async function applyEdit() {
    setBusy(true)
    setErr(null)
    try {
      const v = await api.validate(draft.expression, input)
      const span = 99
      const res = await api.verify(draft.expression, input, draft.start, draft.start + span, 3)
      onChange({
        ...c,
        title: draft.title,
        statement: draft.statement,
        latex: v.latex,
        check: { expression: draft.expression, start: draft.start },
        edited: true,
        source: c.source === 'ai' || c.source === 'engine-rules' ? c.source : 'user',
        precheck: { status: res.status, headline: res.headline, range: res.range, counterexamples: res.counterexamples.slice(0, 3), statement_latex: res.statement_latex },
      })
      setEditing(false)
    } catch (e) {
      setErr(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <article
      className={`relative flex flex-col rounded-lg border bg-card p-5 transition ${selected ? 'border-ink shadow-[4px_4px_0_#1b1f2a]' : 'border-rule hover:border-ink-3'}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="font-mono text-[11px] tracking-[0.2em] text-accent">CONJECTURE {String(index + 1).padStart(2, '0')}</div>
        <div className="flex flex-wrap justify-end gap-1.5">
          {c.novelty === 'known' ? (
            <span className="rounded-full bg-paper-2 px-2 py-0.5 text-[11px] text-ink-2" title={c.known_as}>알려진 결과</span>
          ) : (
            <span className="rounded-full border border-dashed border-ink-3 px-2 py-0.5 text-[11px] text-ink-3" title="이 추측이 새로운 것인지 확인되지 않았습니다">독창성 미확인</span>
          )}
          {c.edited && <span className="rounded-full bg-accent-soft px-2 py-0.5 text-[11px] text-accent">수정됨</span>}
        </div>
      </div>

      {!editing ? (
        <>
          <h3 className="mt-2 font-display text-xl font-semibold leading-snug">{c.title}</h3>
          {c.statement && <p className="mt-2 text-sm text-ink-2"><MathText text={c.statement} /></p>}
          {(c.latex || pre?.statement_latex) && (
            <div className="mt-3 rounded-md bg-paper px-3 py-2"><MathRenderer latex={c.latex || pre?.statement_latex || ''} display /></div>
          )}
          <div className="mt-2 flex items-center gap-2 font-mono text-[11px] text-ink-3">
            <span>검증식</span><code className="rounded bg-paper-2 px-1.5 py-0.5 text-ink-2">{c.check.expression || '—'}</code>
            <span>n ≥ {c.check.start}</span>
          </div>
        </>
      ) : (
        <div className="mt-3 space-y-2">
          <input className={inputCls + ' font-sans'} value={draft.title} onChange={e => setDraft({ ...draft, title: e.target.value })} aria-label="제목" />
          <textarea className={inputCls + ' font-sans'} rows={2} value={draft.statement} onChange={e => setDraft({ ...draft, statement: e.target.value })} aria-label="명제" />
          <div className="flex gap-2">
            <input className={inputCls} value={draft.expression} onChange={e => setDraft({ ...draft, expression: e.target.value })} aria-label="검증식" placeholder="예: sum(2k-1, k, 1, n) == n^2" />
            <input className={inputCls + ' w-20'} type="number" value={draft.start} onChange={e => setDraft({ ...draft, start: Number(e.target.value) })} aria-label="시작 n" />
          </div>
          <ErrorBox message={err} />
          <div className="flex gap-2">
            <Button variant="primary" icon={<Check className="h-4 w-4" />} loading={busy} onClick={applyEdit}>적용하고 예비 검증</Button>
            <Button variant="ghost" icon={<X className="h-4 w-4" />} onClick={() => { setEditing(false); setErr(null) }}>취소</Button>
          </div>
        </div>
      )}

      {pre && (
        <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
          <StatusBadge status={pre.status} />
          <span className="text-ink-2">{pre.headline}</span>
          {pre.status !== 'UNVERIFIED' && <span className="text-ink-3">(엔진 예비 검증)</span>}
        </div>
      )}

      <dl className="mt-4 space-y-3 text-sm">
        {c.rationale && (<div><dt className="text-[11px] font-semibold uppercase tracking-wider text-ink-3">생성 근거</dt><dd className="text-ink-2"><MathText text={c.rationale} /></dd></div>)}
        {c.conditions && (<div><dt className="text-[11px] font-semibold uppercase tracking-wider text-ink-3">예상 성립 조건</dt><dd className="text-ink-2">{c.conditions}</dd></div>)}
        {c.verification_method && (<div><dt className="text-[11px] font-semibold uppercase tracking-wider text-ink-3">검증 방법</dt><dd className="text-ink-2">{c.verification_method}</dd></div>)}
        {c.novelty === 'known' && c.known_as && (<div><dt className="text-[11px] font-semibold uppercase tracking-wider text-ink-3">알려진 이름</dt><dd className="text-ink-2">{c.known_as}</dd></div>)}
      </dl>
      {c.concepts.length > 0 && <div className="mt-3 flex flex-wrap gap-1.5">{c.concepts.map(x => <Chip key={x}>{x}</Chip>)}</div>}
      {c.follow_up_questions.length > 0 && (
        <div className="mt-4 border-t border-rule pt-3">
          <div className="mb-1.5 flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider text-ink-3"><HelpCircle className="h-3.5 w-3.5" />추가 탐구 질문</div>
          <ul className="space-y-1">
            {c.follow_up_questions.map(q => (
              <li key={q}>
                {onAsk ? (
                  <button className="group flex items-start gap-1.5 text-left text-sm text-ink-2 hover:text-accent" onClick={() => onAsk(q)} title="이 질문으로 새 추측 생성">
                    <Sparkles className="mt-0.5 h-3.5 w-3.5 shrink-0 opacity-50 group-hover:opacity-100" />{q}
                  </button>
                ) : <span className="text-sm text-ink-2">{q}</span>}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-5 flex flex-wrap gap-2 pt-1">
        <Button variant={selected ? 'accent' : 'primary'} onClick={onSelect} icon={<ArrowRight className="h-4 w-4" />}>
          {selected ? '선택됨 · 검증하기' : '이 추측 선택'}
        </Button>
        {!editing && (
          <Button variant="ghost" icon={<Pencil className="h-4 w-4" />} onClick={() => { setDraft({ title: c.title, statement: c.statement, expression: c.check.expression, start: c.check.start }); setEditing(true) }}>
            직접 수정
          </Button>
        )}
        {c.edited && !editing && (
          <span className="flex items-center gap-1 text-[11px] text-ink-3"><RotateCcw className="h-3 w-3" />수정 후 재검증됨</span>
        )}
      </div>
    </article>
  )
}
