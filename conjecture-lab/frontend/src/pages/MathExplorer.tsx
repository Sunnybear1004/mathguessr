import { ArrowRight, RefreshCw, Sparkles } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { MathRenderer, MathText } from '../components/common/MathRenderer'
import { Button, Empty, ErrorBox, Notice, PageTitle, Panel, StatusBadge, inputCls } from '../components/common/ui'
import { DraftProofHeader, EngineProofView, ProofSteps } from '../components/conjecture/ProofView'
import { api, errorMessage } from '../services/api'
import { useLab } from '../state/LabContext'

function Section({ no, title, children }: { no: number; title: string; children: React.ReactNode }) {
  return (
    <section className="grid gap-4 border-t border-rule py-6 md:grid-cols-[180px_1fr]">
      <div>
        <div className="font-mono text-xs text-accent">{String(no).padStart(2, '0')}</div>
        <h3 className="font-display text-lg font-semibold">{title}</h3>
      </div>
      <div className="min-w-0">{children}</div>
    </section>
  )
}

export default function MathExplorer() {
  const { session, update, selected, status } = useLab()
  const nav = useNavigate()
  const [busy, setBusy] = useState(false)
  const [extBusy, setExtBusy] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const e = session.explanation && session.explanation.conjecture_id === selected?.id ? session.explanation : null
  const auto = useRef(false)

  async function run() {
    if (!selected) return
    setBusy(true)
    setErr(null)
    try {
      update({ explanation: await api.explain(selected, session.verification, session.input) })
    } catch (er) {
      setErr(errorMessage(er))
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => {
    if (selected && !e && !auto.current) { auto.current = true; run() }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected?.id])

  async function extend(q: string) {
    if (!session.input && !session.topic) return
    setExtBusy(q)
    setErr(null)
    try {
      const res = await api.generate(session.input, session.input ? undefined : session.topic, q)
      update({ conjectures: [...res.conjectures, ...session.conjectures], generationMode: res.mode, generationWarnings: res.warnings })
      nav('/conjecture')
    } catch (er) {
      setErr(errorMessage(er))
    } finally {
      setExtBusy(null)
    }
  }

  if (!selected) {
    return (
      <div>
        <PageTitle step="04 · Math Explorer" title="수학적 원리 탐구" subtitle="추측이 왜 성립하는지(또는 왜 틀렸는지)를 단계별로 탐구합니다." />
        <Empty title="선택된 추측이 없습니다" action={<Link to="/conjecture"><Button>Conjecture Lab으로</Button></Link>} />
      </div>
    )
  }

  return (
    <div>
      <PageTitle step="04 · Math Explorer" title="수학적 원리 탐구" subtitle="엔진이 확인한 내용과 AI가 쓴 설명·증명 초안을 구분해 보여줍니다. 증명 상태는 언제나 엔진의 검증 결과를 따릅니다." />

      <Panel>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="font-mono text-[11px] tracking-[0.2em] text-accent">SELECTED CONJECTURE</div>
            <h2 className="font-display text-2xl font-semibold">{selected.title}</h2>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge status={status} withDesc />
            <Button variant="ghost" loading={busy} onClick={run} icon={<RefreshCw className="h-4 w-4" />}>다시 분석</Button>
          </div>
        </div>
        <div className="mt-3 rounded-md bg-paper px-4 py-3"><MathRenderer latex={e?.statement_latex || selected.latex} display /></div>
        {!session.verification && <Notice>아직 검증 실험을 하지 않아 예비 검증 결과를 기준으로 설명합니다. <Link to="/verify" className="underline">검증 실험실</Link>에서 범위를 넓혀 확인해 보세요.</Notice>}
        <ErrorBox message={err} onClose={() => setErr(null)} />
        {e?.warnings.map(w => <div key={w} className="mt-3"><Notice tone="warn">{w}</Notice></div>)}
        {busy && !e && <p className="mt-4 text-sm text-ink-3">원리를 분석하는 중…</p>}

        {e && (
          <div className="mt-4">
            <div className="mb-2 text-xs text-ink-3">설명 출처: {e.mode === 'ai' ? 'AI (엔진 검증 결과를 입력으로 사용)' : '엔진 + 템플릿 (오프라인)'}</div>
            <Section no={1} title="수학적 정의">
              <p className="text-[15px] leading-relaxed"><MathText text={e.definition} /></p>
              {e.definition_latex && <MathRenderer latex={e.definition_latex} display />}
            </Section>
            {e.origin && <Section no={2} title="추측이 만들어진 이유"><p className="text-sm leading-relaxed text-ink-2"><MathText text={e.origin} /></p></Section>}
            {e.concepts.length > 0 && (
              <Section no={3} title="사용된 개념">
                <dl className="grid gap-3 sm:grid-cols-2">
                  {e.concepts.map(c => (
                    <div key={c.name} className="rounded-md border border-rule p-3"><dt className="font-medium">{c.name}</dt><dd className="mt-1 text-sm text-ink-2"><MathText text={c.description || '—'} /></dd></div>
                  ))}
                </dl>
              </Section>
            )}
            {e.derivation.length > 0 && (
              <Section no={4} title="수식의 유도 과정">
                <ol className="space-y-4">
                  {e.derivation.map((d, i) => (
                    <li key={i}>
                      <div className="text-sm font-medium">{i + 1}. {d.title}</div>
                      {d.latex && <div className="overflow-x-auto"><MathRenderer latex={d.latex} display /></div>}
                      <p className="text-sm text-ink-2"><MathText text={d.explanation} /></p>
                    </li>
                  ))}
                </ol>
              </Section>
            )}
            <Section no={5} title="증명">
              <div className="space-y-4">
                {e.engine_proof && <EngineProofView proof={e.engine_proof} />}
                {e.proof && (
                  <div>
                    <DraftProofHeader kind={e.proof.status} />
                    {e.proof.method && <div className="mb-2 text-sm font-medium">{e.proof.method}</div>}
                    {e.proof.steps.length > 0 && <ProofSteps steps={e.proof.steps} />}
                    {e.proof.conclusion && <p className="mt-3 text-sm text-ink-2"><MathText text={e.proof.conclusion} /></p>}
                  </div>
                )}
                {!e.engine_proof && !e.proof && <p className="text-sm text-ink-3">증명 정보가 없습니다.</p>}
              </div>
            </Section>
            {e.alternative_proofs.length > 0 && (
              <Section no={6} title="다른 증명 방법">
                <ul className="space-y-2">{e.alternative_proofs.map(p => <li key={p.method} className="text-sm"><b>{p.method}</b> — <span className="text-ink-2"><MathText text={p.outline} /></span></li>)}</ul>
              </Section>
            )}
            {e.related_properties.length > 0 && (
              <Section no={7} title="관련된 수학적 성질">
                <ul className="space-y-2">{e.related_properties.map(p => <li key={p.name} className="text-sm"><b>{p.name}</b> — <span className="text-ink-2"><MathText text={p.description} /></span></li>)}</ul>
              </Section>
            )}
            {e.extensions.length > 0 && (
              <Section no={8} title="확장 방향">
                <ul className="space-y-2">
                  {e.extensions.map(q => (
                    <li key={q} className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-rule p-3">
                      <span className="text-sm"><MathText text={q} /></span>
                      <Button variant="ghost" loading={extBusy === q} disabled={!session.input && !session.topic} onClick={() => extend(q)} icon={<Sparkles className="h-4 w-4" />}>새 추측으로 확장</Button>
                    </li>
                  ))}
                </ul>
              </Section>
            )}
          </div>
        )}
      </Panel>

      <Panel title="나의 메모" kicker="Notes" className="mt-6">
        <textarea className={inputCls + ' font-sans'} rows={4} value={session.notes} onChange={ev => update({ notes: ev.target.value })} placeholder="관찰한 점, 증명 아이디어, 다음에 해볼 것…" />
        <div className="mt-3 flex justify-end">
          <Link to="/research"><Button variant="ghost" icon={<ArrowRight className="h-4 w-4" />}>탐구 기록으로</Button></Link>
        </div>
      </Panel>
    </div>
  )
}
