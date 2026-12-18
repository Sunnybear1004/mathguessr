import { Play, Sigma } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { VerificationChart } from '../components/charts/VerificationChart'
import { MathRenderer, MathText } from '../components/common/MathRenderer'
import { Button, Empty, ErrorBox, Field, Notice, PageTitle, Panel, STATUS_META, StatusBadge, inputCls } from '../components/common/ui'
import { EngineProofView } from '../components/conjecture/ProofView'
import { api, errorMessage } from '../services/api'
import { useLab } from '../state/LabContext'

export default function Verification() {
  const { session, update, selected, health } = useLab()
  const nav = useNavigate()
  const v = session.verification
  const dataEnd = session.input && session.input.kind === 'terms' && session.analysis ? session.analysis.terms.at(-1)?.n : undefined
  const [statement, setStatement] = useState(selected?.check.expression ?? '')
  const [start, setStart] = useState(selected?.check.start ?? 1)
  const [end, setEnd] = useState((selected?.check.start ?? 1) + 499)
  const [maxCe, setMaxCe] = useState(10)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)

  useEffect(() => {
    if (!selected) return
    setStatement(v?.statement ?? selected.check.expression)
    setStart(v?.range.start ?? selected.check.start)
    setEnd(v?.range.end ?? selected.check.start + 499)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected?.id])

  if (!selected) {
    return (
      <div>
        <PageTitle step="03 · Verification" title="검증 실험실" subtitle="추측을 정확한 계산으로 검증하고 반례를 찾습니다." />
        <Empty title="선택된 추측이 없습니다" action={<Link to="/conjecture"><Button>Conjecture Lab으로</Button></Link>}>추측 카드에서 ‘이 추측 선택’을 누르세요.</Empty>
      </div>
    )
  }

  async function run() {
    setBusy(true)
    setErr(null)
    try {
      const res = await api.verify(statement, session.input, start, end, maxCe)
      const changed = statement.trim() !== selected!.check.expression.trim()
      update({
        verification: res,
        explanation: null,
        conjectures: changed
          ? session.conjectures.map(c => (c.id === selected!.id ? { ...c, check: { expression: statement, start }, latex: res.statement_latex, edited: true } : c))
          : session.conjectures,
      })
    } catch (e) {
      setErr(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const span = health?.limits.max_verify_span ?? 10000

  return (
    <div>
      <PageTitle step="03 · Verification" title="검증 실험실" subtitle="모든 값은 정수·유리수 정확 산술로 계산합니다. 수치 실험으로는 SUPPORTED까지만 판정하며, PROVEN은 엔진이 엄밀한 논증(기호 항등식, 완전 잉여계, 귀납법)을 확인한 경우에만 표시합니다." />

      <div className="grid gap-6 xl:grid-cols-[1fr_1.4fr]">
        <div className="space-y-6">
          <Panel title={selected.title} kicker="Selected conjecture">
            {selected.statement && <p className="text-sm text-ink-2"><MathText text={selected.statement} /></p>}
            <div className="mt-3 rounded-md bg-paper px-3 py-2"><MathRenderer latex={v?.statement_latex || selected.latex || selected.precheck?.statement_latex || ''} display /></div>
          </Panel>

          <Panel title="검증 설정" kicker="Setup">
            <form className="space-y-4" onSubmit={e => { e.preventDefault(); run() }}>
              <Field label="검증할 명제 (수정 가능)" hint="수정하면 추측 카드에도 반영되고 다시 검증합니다.">
                <textarea className={inputCls} rows={2} value={statement} onChange={e => setStatement(e.target.value)} />
              </Field>
              <div className="grid grid-cols-3 gap-3">
                <Field label="시작 n"><input type="number" className={inputCls} value={start} onChange={e => setStart(Number(e.target.value))} /></Field>
                <Field label="끝 n" hint={`최대 ${span}개`}><input type="number" className={inputCls} value={end} onChange={e => setEnd(Number(e.target.value))} /></Field>
                <Field label="반례 최대"><input type="number" min={1} max={50} className={inputCls} value={maxCe} onChange={e => setMaxCe(Number(e.target.value))} /></Field>
              </div>
              {dataEnd !== undefined && statement.includes('a(') && (
                <Notice>입력한 항이 a({dataEnd})까지이므로 a(n)을 쓰는 명제는 그 범위까지만 검사됩니다.</Notice>
              )}
              <ErrorBox message={err} onClose={() => setErr(null)} />
              <Button type="submit" loading={busy} icon={<Play className="h-4 w-4" />}>검증 실행</Button>
            </form>
          </Panel>
        </div>

        <div className="space-y-6">
          {!v ? (
            <Empty title="검증을 실행하세요">범위를 넓게 잡을수록 반례를 찾을 가능성이 커집니다. 다만 범위 안에서 성립해도 증명은 아닙니다.</Empty>
          ) : (
            <>
              <Panel>
                <div className="flex flex-wrap items-center gap-3">
                  <StatusBadge status={v.status} size="lg" />
                  <span className="text-sm text-ink-2">{STATUS_META[v.status].desc}</span>
                </div>
                <p className="mt-3 font-display text-xl">{v.headline}</p>
                <div className="mt-4 grid grid-cols-3 gap-2 text-center">
                  {[['검사한 값', v.checked], ['성립', v.passed], ['반례', v.counterexamples.length]].map(([k, val]) => (
                    <div key={String(k)} className="rounded-md bg-paper py-2"><div className="text-[11px] text-ink-3">{k}</div><div className="font-mono text-2xl font-semibold num">{val}</div></div>
                  ))}
                </div>
                <div className="mt-2 text-right font-mono text-[11px] text-ink-3">n = {v.range.start} ~ {v.range.last_checked ?? '—'} · {v.elapsed_seconds}s</div>
                {v.notes.length > 0 && <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-ink-2">{v.notes.map(n => <li key={n}>{n}</li>)}</ul>}
              </Panel>

              {v.series.length > 0 && <Panel title="계산 결과" kicker="Plot"><VerificationChart result={v} /></Panel>}

              {v.counterexamples.length > 0 && (
                <Panel title="반례 목록" kicker="Counterexamples">
                  <table className="w-full font-mono text-sm num">
                    <thead><tr className="text-left text-[11px] text-ink-3"><th className="py-1">n</th><th>좌변</th><th>{v.relation ? '우변' : ''}</th></tr></thead>
                    <tbody>
                      {v.counterexamples.map(c => (
                        <tr key={c.n} className="border-t border-rule">
                          <td className="py-1.5 text-refuted">{c.n}</td>
                          <td className="max-w-[16rem] truncate" title={c.lhs}>{v.relation === null ? '거짓 (0)' : c.lhs}</td>
                          <td className="max-w-[16rem] truncate" title={c.rhs ?? ''}>{c.rhs ?? ''}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </Panel>
              )}

              {v.proof && <EngineProofView proof={v.proof} />}

              <div className="flex justify-end">
                <Button variant="accent" icon={<Sigma className="h-4 w-4" />} onClick={() => nav('/explore')}>수학적 원리 분석</Button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
