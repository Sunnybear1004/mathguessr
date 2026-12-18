import { ArrowRight, BookOpenCheck, FlaskConical, Lightbulb, Microscope, Sigma } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { MathRenderer } from '../components/common/MathRenderer'
import { Button, Panel, StatusBadge } from '../components/common/ui'
import { api } from '../services/api'
import { DEFAULT_INPUT, useLab } from '../state/LabContext'
import type { ResearchSummary, SequenceInput } from '../types'

export const SUGGESTIONS: { title: string; latex: string; desc: string; input?: Partial<SequenceInput>; topic?: string }[] = [
  { title: '연속하는 홀수', latex: '1, 3, 5, 7, 9, \\dots', desc: '홀수를 차례로 더하면 무엇이 될까?', input: { kind: 'terms', text: '1, 3, 5, 7, 9, 11, 13, 15' } },
  { title: '삼각수', latex: '1, 3, 6, 10, 15, \\dots', desc: '점을 삼각형으로 쌓은 개수의 규칙', input: { kind: 'terms', text: '1, 3, 6, 10, 15, 21, 28, 36' } },
  { title: '오일러의 다항식', latex: 'n^2 + n + 41', desc: '계속 소수만 나올까?', input: { kind: 'formula', text: 'n^2 + n + 41', start: 0, count: 20 } },
  { title: '피보나치 수열', latex: 'a_n = a_{n-1} + a_{n-2}', desc: '이웃한 항의 최대공약수와 나머지의 주기', input: { kind: 'recurrence', text: 'a(n) = a(n-1) + a(n-2)', initial: '1, 1', count: 20 } },
  { title: '하노이의 탑', latex: 'a_n = 2a_{n-1} + 1', desc: '점화식에서 일반항 찾기', input: { kind: 'recurrence', text: 'a(n) = 2a(n-1) + 1', initial: '1', count: 12 } },
  { title: '연속한 세 정수의 곱', latex: 'n^3 - n', desc: '항상 어떤 수의 배수일까?', input: { kind: 'formula', text: 'n^3 - n', start: 2, count: 15 } },
  { title: '1부터 2000까지의 소수', latex: '\\pi(2000)', desc: '소수의 간격과 분포', input: { kind: 'range', range_start: 1, range_end: 2000 } },
  { title: '자연어 주제 (AI)', latex: 'p_{k+1} - p_k', desc: '소수 사이의 간격에는 어떤 규칙이 있을까?', topic: '소수 사이의 간격에는 어떤 규칙이 있을까?' },
]

const FLOW = [
  { to: '/pattern', Icon: Microscope, t: 'Pattern Lab', d: '차분·보간·점화식·정수론으로 규칙을 찾습니다.' },
  { to: '/conjecture', Icon: Lightbulb, t: 'Conjecture Lab', d: '분석 결과에서 추측 후보를 만듭니다.' },
  { to: '/verify', Icon: FlaskConical, t: 'Verification', d: '정확한 계산과 반례 탐색으로 검증합니다.' },
  { to: '/explore', Icon: Sigma, t: 'Math Explorer', d: '원리·유도·증명을 단계별로 탐구합니다.' },
  { to: '/research', Icon: BookOpenCheck, t: 'My Research', d: '탐구를 저장하고 보고서로 내보냅니다.' },
]

export default function Dashboard() {
  const { reset, update, load, health } = useLab()
  const nav = useNavigate()
  const [recent, setRecent] = useState<ResearchSummary[] | null>(null)

  useEffect(() => { api.listResearch().then(r => setRecent(r.slice(0, 5))).catch(() => setRecent([])) }, [])

  function start(s: (typeof SUGGESTIONS)[number]) {
    reset()
    if (s.topic) {
      update({ topic: s.topic, input: null })
      nav('/pattern', { state: { mode: 'topic' } })
    } else {
      update({ input: { ...DEFAULT_INPUT, ...s.input } as SequenceInput })
      nav('/pattern', { state: { autorun: true } })
    }
  }

  async function open(id: number) {
    load(await api.getResearch(id))
    nav('/conjecture')
  }

  return (
    <div className="space-y-10">
      <section className="relative overflow-hidden rounded-xl border border-ink bg-ink px-6 py-10 text-paper md:px-10 md:py-14">
        <div className="pointer-events-none absolute -right-6 -top-10 select-none font-display text-[220px] leading-none text-white/[0.04]">∑</div>
        <div className="font-mono text-xs tracking-[0.3em] text-accent">CONJECTURE LAB</div>
        <h1 className="mt-4 max-w-3xl font-display text-4xl font-semibold leading-[1.1] tracking-tight md:text-5xl">
          Discover. Conjecture.<br />Verify. Understand.
        </h1>
        <p className="mt-5 max-w-2xl text-[15px] leading-relaxed text-paper/75">
          정답을 알려주는 곳이 아니라, 수의 규칙을 직접 발견하는 실험실입니다.
          수학 엔진이 정확하게 계산하고, AI는 그 결과에서 추측을 세우고 원리를 설명합니다.
          유한한 사례에서 성립한 것은 <b className="text-paper">증명이 아니라는 것</b>을 늘 구분해 보여줍니다.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Button variant="accent" onClick={() => { reset(); nav('/pattern') }} icon={<ArrowRight className="h-4 w-4" />}>새로운 탐구 시작</Button>
          <Link to="/research" className="inline-flex items-center rounded-md border border-paper/30 px-4 py-2 text-sm text-paper hover:bg-white/10">탐구 기록 보기</Link>
        </div>
        {health && !health.ai_enabled && (
          <p className="mt-6 text-xs text-paper/55">현재 오프라인 모드: AI 키가 없어 추측은 엔진 규칙으로 생성됩니다. 백엔드 .env에 LLM_API_KEY를 넣으면 AI가 연결됩니다.</p>
        )}
      </section>

      <section>
        <div className="mb-3 flex items-end justify-between">
          <h2 className="font-display text-2xl font-semibold">추천 탐구 주제</h2>
          <span className="text-xs text-ink-3">누르면 바로 분석을 시작합니다</span>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {SUGGESTIONS.map(s => (
            <button key={s.title} onClick={() => start(s)} className="group rounded-lg border border-rule bg-card p-4 text-left transition hover:-translate-y-0.5 hover:border-ink hover:shadow-[3px_3px_0_#1b1f2a]">
              <div className="h-8 overflow-hidden text-ink"><MathRenderer latex={s.latex} /></div>
              <div className="mt-2 font-medium">{s.title}</div>
              <div className="mt-0.5 text-xs text-ink-2">{s.desc}</div>
            </button>
          ))}
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-5">
        <Panel title="탐구의 흐름" kicker="Workflow" className="lg:col-span-3">
          <ol className="grid gap-2">
            {FLOW.map(({ to, Icon, t, d }, i) => (
              <li key={to}>
                <Link to={to} className="flex items-center gap-4 rounded-md px-2 py-2.5 hover:bg-paper">
                  <span className="font-mono text-xs text-ink-3">{String(i + 1).padStart(2, '0')}</span>
                  <Icon className="h-5 w-5 text-accent" />
                  <span className="flex-1"><span className="block font-medium">{t}</span><span className="text-xs text-ink-2">{d}</span></span>
                  <ArrowRight className="h-4 w-4 text-ink-3" />
                </Link>
              </li>
            ))}
          </ol>
        </Panel>
        <Panel title="최근 탐구" kicker="Recent" className="lg:col-span-2" actions={<Link to="/research" className="text-xs underline">전체 보기</Link>}>
          {recent === null ? <div className="text-sm text-ink-3">불러오는 중…</div> : recent.length === 0 ? (
            <div className="text-sm text-ink-3">아직 저장된 탐구가 없습니다. 탐구를 진행한 뒤 상단의 ‘기록에 저장’을 누르세요.</div>
          ) : (
            <ul className="divide-y divide-rule">
              {recent.map(r => (
                <li key={r.id}>
                  <button onClick={() => open(r.id)} className="flex w-full items-center gap-3 py-2.5 text-left hover:text-accent">
                    <span className="flex-1 truncate text-sm font-medium">{r.title}</span>
                    <StatusBadge status={r.status} />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>
    </div>
  )
}
