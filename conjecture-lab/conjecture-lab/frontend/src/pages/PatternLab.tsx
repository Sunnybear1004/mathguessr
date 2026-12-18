import { Lightbulb, Microscope, Play } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { DifferenceChart } from '../components/charts/DifferenceChart'
import { SequenceChart } from '../components/charts/SequenceChart'
import { DifferenceTable, GeneralTermPanel, NumberTheoryPanel, RangePanel, RecurrencePanel } from '../components/lab/AnalysisPanels'
import { MathRenderer } from '../components/common/MathRenderer'
import { Button, Empty, ErrorBox, Field, Notice, PageTitle, Panel, inputCls } from '../components/common/ui'
import { api, errorMessage } from '../services/api'
import { DEFAULT_INPUT, useLab } from '../state/LabContext'
import type { InputKind, PatternOptions, SequenceInput } from '../types'

type Mode = InputKind | 'topic'
const TABS: { id: Mode; label: string; hint: string }[] = [
  { id: 'terms', label: '수열 직접 입력', hint: '쉼표나 공백으로 구분 · 정수, 소수, 분수(3/4)' },
  { id: 'formula', label: '일반항', hint: 'a(n) = n^2 + 1 처럼 n에 대한 식' },
  { id: 'recurrence', label: '점화식', hint: 'a(n-1), a(n-2)… 로 이전 항을 사용' },
  { id: 'range', label: '정수 범위', hint: '구간의 소수·간격·나머지 분포' },
  { id: 'topic', label: '자연어 주제', hint: 'AI 연결 필요' },
]

export default function PatternLab() {
  const { session, update, health } = useLab()
  const nav = useNavigate()
  const loc = useLocation() as { state?: { autorun?: boolean; mode?: Mode } }
  const [mode, setMode] = useState<Mode>(loc.state?.mode ?? (session.input?.kind ?? (session.topic ? 'topic' : 'terms')))
  const [form, setForm] = useState<SequenceInput>(session.input ?? DEFAULT_INPUT)
  const [topic, setTopic] = useState(session.topic)
  const [guidance, setGuidance] = useState('')
  const [opts, setOpts] = useState<PatternOptions>({ differences: true, interpolation: true, recurrence: true, number_theory: true })
  const [busy, setBusy] = useState<'analyze' | 'generate' | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const autoran = useRef(false)
  const a = session.analysis

  const set = (patch: Partial<SequenceInput>) => setForm(f => ({ ...f, ...patch }))

  async function runAnalyze(input: SequenceInput = { ...form, kind: mode as InputKind }) {
    setBusy('analyze')
    setErr(null)
    try {
      const analysis = await api.analyze(input, opts)
      update({ input, topic: '', analysis, conjectures: [], selectedId: null, verification: null, explanation: null, generationMode: null, generationWarnings: [] })
    } catch (e) {
      setErr(errorMessage(e))
    } finally {
      setBusy(null)
    }
  }

  async function runGenerate() {
    setBusy('generate')
    setErr(null)
    try {
      const isTopic = mode === 'topic'
      const res = await api.generate(isTopic ? null : session.input, isTopic ? topic : undefined, guidance)
      update({
        ...(isTopic ? { topic, input: null, analysis: null } : {}),
        conjectures: res.conjectures, generationMode: res.mode, generationWarnings: res.warnings,
        selectedId: null, verification: null, explanation: null,
      })
      nav('/conjecture')
    } catch (e) {
      setErr(errorMessage(e))
    } finally {
      setBusy(null)
    }
  }

  useEffect(() => {
    if (loc.state?.autorun && session.input && !autoran.current) {
      autoran.current = true
      setForm(session.input)
      setMode(session.input.kind)
      runAnalyze(session.input)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const tab = TABS.find(t => t.id === mode)!
  const stale = a && session.input && JSON.stringify(session.input) !== JSON.stringify({ ...form, kind: mode })

  return (
    <div>
      <PageTitle step="01 · Pattern Lab" title="패턴 발견" subtitle="수학 엔진(SymPy)이 정확한 산술로 차분, 보간, 점화식, 정수론 성질을 계산합니다. 이 단계에서는 AI를 사용하지 않습니다." />

      <Panel className="mb-6">
        <div className="mb-4 flex flex-wrap gap-1 border-b border-rule">
          {TABS.map(t => (
            <button key={t.id} onClick={() => setMode(t.id)} className={`-mb-px border-b-2 px-3 py-2 text-sm transition ${mode === t.id ? 'border-accent font-semibold text-ink' : 'border-transparent text-ink-2 hover:text-ink'}`}>
              {t.label}
            </button>
          ))}
        </div>

        <form onSubmit={e => { e.preventDefault(); if (mode === 'topic') runGenerate(); else runAnalyze() }} className="space-y-4">
          {mode === 'terms' && (
            <Field label="수열의 항" hint={tab.hint}>
              <input className={inputCls} value={form.text} onChange={e => set({ text: e.target.value })} placeholder="1, 4, 9, 16, 25" />
            </Field>
          )}
          {mode === 'formula' && (
            <Field label="일반항" hint={tab.hint + ' · 함수: sqrt, factorial(n!), binomial, fib, Mod, gcd, prime …'}>
              <input className={inputCls} value={form.text} onChange={e => set({ text: e.target.value })} placeholder="a(n) = n^2 + 1" />
            </Field>
          )}
          {mode === 'recurrence' && (
            <div className="grid gap-4 md:grid-cols-3">
              <div className="md:col-span-2"><Field label="점화식" hint={tab.hint}>
                <input className={inputCls} value={form.text} onChange={e => set({ text: e.target.value })} placeholder="a(n) = a(n-1) + a(n-2)" />
              </Field></div>
              <Field label="초기항" hint="점화식 계수만큼 필요">
                <input className={inputCls} value={form.initial} onChange={e => set({ initial: e.target.value })} placeholder="1, 1" />
              </Field>
            </div>
          )}
          {(mode === 'formula' || mode === 'recurrence' || mode === 'terms') && (
            <div className="grid max-w-md grid-cols-2 gap-4">
              <Field label="시작 인덱스 n₀" hint="첫 항이 a(n₀)">
                <input type="number" className={inputCls} value={form.start} onChange={e => set({ start: Number(e.target.value) })} />
              </Field>
              {mode !== 'terms' && (
                <Field label="생성할 항 개수" hint={`3 ~ ${health?.limits.max_terms ?? 200}`}>
                  <input type="number" min={3} max={200} className={inputCls} value={form.count} onChange={e => set({ count: Number(e.target.value) })} />
                </Field>
              )}
            </div>
          )}
          {mode === 'range' && (
            <div className="grid max-w-md grid-cols-2 gap-4">
              <Field label="시작"><input type="number" className={inputCls} value={form.range_start} onChange={e => set({ range_start: Number(e.target.value) })} /></Field>
              <Field label="끝" hint={`최대 ${health?.limits.max_range ?? 20000}개`}><input type="number" className={inputCls} value={form.range_end} onChange={e => set({ range_end: Number(e.target.value) })} /></Field>
            </div>
          )}
          {mode === 'topic' && (
            <>
              <Field label="탐구 주제" hint="AI가 주제를 해석해 엔진으로 검증할 수 있는 추측을 만듭니다.">
                <textarea className={inputCls + ' font-sans'} rows={3} value={topic} onChange={e => setTopic(e.target.value)} placeholder="소수 사이의 간격에는 어떤 규칙이 있을까?" />
              </Field>
              {health && !health.ai_enabled && <Notice tone="warn">자연어 주제는 AI 연결이 필요합니다. 지금은 오프라인 모드이므로 수열 또는 정수 범위 입력을 사용하세요.</Notice>}
            </>
          )}

          {mode !== 'topic' && (
            <div className="flex flex-wrap gap-x-5 gap-y-2 text-sm text-ink-2">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-ink-3">분석 옵션</span>
              {([['differences', '유한차분'], ['interpolation', '다항식 보간'], ['recurrence', '점화식 탐색'], ['number_theory', '정수론']] as const).map(([k, l]) => (
                <label key={k} className="flex items-center gap-1.5">
                  <input type="checkbox" checked={opts[k]} onChange={e => setOpts({ ...opts, [k]: e.target.checked })} />{l}
                </label>
              ))}
            </div>
          )}
          <ErrorBox message={err} onClose={() => setErr(null)} />
          <div className="flex flex-wrap gap-2">
            {mode === 'topic' ? (
              <Button type="submit" variant="accent" loading={busy === 'generate'} disabled={!topic.trim() || !health?.ai_enabled} icon={<Lightbulb className="h-4 w-4" />}>AI 추측 생성</Button>
            ) : (
              <Button type="submit" loading={busy === 'analyze'} icon={<Play className="h-4 w-4" />}>패턴 분석</Button>
            )}
          </div>
        </form>
      </Panel>

      {mode !== 'topic' && !a && !busy && (
        <Empty title="아직 분석 결과가 없습니다">수열이나 정수 범위를 입력하고 ‘패턴 분석’을 누르세요. 대시보드의 추천 주제로 시작할 수도 있습니다.</Empty>
      )}

      {a && mode !== 'topic' && (
        <div className="space-y-6">
          {stale && <Notice tone="warn">입력이 바뀌었습니다. 아래 결과는 이전 입력({a.source.label})에 대한 것입니다.</Notice>}
          <Panel title="발견한 패턴 요약" kicker="Findings" actions={
            <div className="flex flex-wrap items-center gap-2">
              <input className={inputCls + ' w-64 font-sans text-xs'} value={guidance} onChange={e => setGuidance(e.target.value)} placeholder="(선택) AI에게 탐구 방향 힌트" />
              <Button variant="accent" loading={busy === 'generate'} onClick={runGenerate} icon={<Lightbulb className="h-4 w-4" />}>
                {health?.ai_enabled ? 'AI 추측 생성' : '추측 생성 (규칙 기반)'}
              </Button>
            </div>
          }>
            <div className="mb-3 text-xs text-ink-3">입력: {a.source.label}{a.source.rule_latex && <> · <MathRenderer latex={`a_n = ${a.source.rule_latex}`} /></>}</div>
            <ul className="space-y-1.5">
              {a.summary.map(s => <li key={s} className="flex gap-2 text-sm"><Microscope className="mt-0.5 h-4 w-4 shrink-0 text-accent" />{s}</li>)}
            </ul>
            <div className="mt-4 rounded-md border border-dashed border-rule p-3">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-ink-3">한계</div>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-ink-2">{a.limitations.map(l => <li key={l}>{l}</li>)}</ul>
            </div>
          </Panel>

          {a.range_analysis ? <RangePanel analysis={a} /> : (
            <>
              <div className="grid gap-6 xl:grid-cols-2">
                <Panel title="수열 그래프" kicker="Plot"><SequenceChart analysis={a} /></Panel>
                {a.finite_differences && (
                  <Panel title="차분 그래프" kicker="Δ">
                    <DifferenceChart table={a.finite_differences.table} start={a.source.start} constantLevel={a.finite_differences.constant_level} />
                  </Panel>
                )}
              </div>
              {a.finite_differences && <Panel title="입력 데이터와 차분표" kicker="Finite differences"><DifferenceTable analysis={a} /></Panel>}
              <div className="grid gap-6 xl:grid-cols-2">
                <GeneralTermPanel analysis={a} />
                <RecurrencePanel analysis={a} />
              </div>
              <NumberTheoryPanel analysis={a} />
            </>
          )}
        </div>
      )}
    </div>
  )
}
