import { Plus, RefreshCw } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ConjectureCard } from '../components/conjecture/ConjectureCard'
import { Button, Empty, ErrorBox, Field, Notice, PageTitle, Panel, inputCls } from '../components/common/ui'
import { api, errorMessage } from '../services/api'
import { useLab } from '../state/LabContext'
import type { Conjecture } from '../types'

export default function ConjectureLab() {
  const { session, update } = useLab()
  const nav = useNavigate()
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const [guidance, setGuidance] = useState('')
  const [own, setOwn] = useState({ title: '', expression: '', start: 1 })
  const [ownBusy, setOwnBusy] = useState(false)
  const canGenerate = Boolean(session.input || session.topic)

  async function regenerate(g = guidance, append = false) {
    setBusy(true)
    setErr(null)
    try {
      const res = await api.generate(session.input, session.input ? undefined : session.topic, g)
      update({
        conjectures: append ? [...res.conjectures, ...session.conjectures] : res.conjectures,
        generationMode: res.mode,
        generationWarnings: res.warnings,
        ...(append ? {} : { selectedId: null, verification: null, explanation: null }),
      })
    } catch (e) {
      setErr(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  function select(c: Conjecture) {
    if (session.selectedId !== c.id) update({ selectedId: c.id, verification: null, explanation: null })
    nav('/verify')
  }

  function change(c: Conjecture) {
    update({
      conjectures: session.conjectures.map(x => (x.id === c.id ? c : x)),
      ...(session.selectedId === c.id ? { verification: null, explanation: null } : {}),
    })
  }

  async function addOwn() {
    setOwnBusy(true)
    setErr(null)
    try {
      const v = await api.validate(own.expression, session.input)
      const r = await api.verify(own.expression, session.input, own.start, own.start + 99, 3)
      const c: Conjecture = {
        id: Math.random().toString(36).slice(2, 12),
        title: own.title || '나의 추측',
        statement: '',
        latex: v.latex,
        check: { expression: own.expression, start: own.start },
        rationale: '사용자가 직접 세운 추측',
        conditions: '', concepts: [], verification_method: '', follow_up_questions: [],
        novelty: 'unverified', known_as: '', source: 'user',
        precheck: { status: r.status, headline: r.headline, range: r.range, counterexamples: r.counterexamples.slice(0, 3), statement_latex: r.statement_latex },
      }
      update({ conjectures: [...session.conjectures, c] })
      setOwn({ title: '', expression: '', start: own.start })
    } catch (e) {
      setErr(errorMessage(e))
    } finally {
      setOwnBusy(false)
    }
  }

  return (
    <div>
      <PageTitle step="02 · Conjecture Lab" title="추측 생성" subtitle="엔진 분석 결과에서 나온 추측 후보입니다. 각 카드의 상태는 AI의 판단이 아니라, 생성 직후 수학 엔진이 작은 범위에서 다시 계산한 예비 검증 결과입니다." />

      {!canGenerate && session.conjectures.length === 0 ? (
        <Empty title="먼저 패턴을 분석하세요" action={<Link to="/pattern"><Button>Pattern Lab으로</Button></Link>}>
          추측은 수학 엔진의 분석 결과에서 출발합니다.
        </Empty>
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center gap-3">
            {session.generationMode && (
              <span className="rounded-full border border-rule bg-card px-3 py-1 text-xs text-ink-2">
                생성: {session.generationMode === 'ai' ? 'AI (엔진 분석 기반)' : '엔진 규칙 기반 (오프라인)'}
              </span>
            )}
            <div className="ml-auto flex flex-wrap gap-2">
              <input className={inputCls + ' w-72 font-sans text-xs'} value={guidance} onChange={e => setGuidance(e.target.value)} placeholder="(선택) 방향 힌트: 예) 나머지에 대한 추측 위주로" />
              <Button variant="ghost" loading={busy} disabled={!canGenerate} icon={<RefreshCw className="h-4 w-4" />} onClick={() => regenerate()}>다시 생성</Button>
            </div>
          </div>
          {session.generationWarnings.map(w => <Notice key={w} tone="warn">{w}</Notice>)}
          <ErrorBox message={err} onClose={() => setErr(null)} />

          <div className="grid gap-5 lg:grid-cols-2 2xl:grid-cols-3">
            {session.conjectures.map((c, i) => (
              <ConjectureCard
                key={c.id}
                index={i}
                conjecture={c}
                selected={c.id === session.selectedId}
                input={session.input}
                onSelect={() => select(c)}
                onChange={change}
                onAsk={canGenerate ? q => regenerate(q, true) : undefined}
              />
            ))}
          </div>

          <Panel title="직접 추측 세우기" kicker="Your conjecture">
            <div className="grid gap-3 md:grid-cols-[1fr_2fr_100px_auto] md:items-end">
              <Field label="제목"><input className={inputCls + ' font-sans'} value={own.title} onChange={e => setOwn({ ...own, title: e.target.value })} placeholder="나의 추측" /></Field>
              <Field label="검증식" hint="예: sum(a(k), k, 1, n) == n^2 · Mod(a(n), 3) == 1 · isprime(a(n))">
                <input className={inputCls} value={own.expression} onChange={e => setOwn({ ...own, expression: e.target.value })} />
              </Field>
              <Field label="시작 n"><input type="number" className={inputCls} value={own.start} onChange={e => setOwn({ ...own, start: Number(e.target.value) })} /></Field>
              <Button onClick={addOwn} loading={ownBusy} disabled={!own.expression.trim()} icon={<Plus className="h-4 w-4" />}>추가</Button>
            </div>
          </Panel>
        </div>
      )}
    </div>
  )
}
