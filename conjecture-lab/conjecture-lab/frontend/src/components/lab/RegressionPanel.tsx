import { Play } from 'lucide-react'
import { useMemo, useState } from 'react'
import type { Data, Layout } from 'plotly.js-dist-min'
import { INK, PALETTE, Plot } from '../charts/Plot'
import { MathRenderer } from '../common/MathRenderer'
import { Button, ErrorBox, Field, Notice, Panel, inputCls } from '../common/ui'
import { api, errorMessage } from '../../services/api'
import type { RegressionResult } from '../../types'

const SAMPLE = `1, 2.1
2, 4.9
3, 9.2
4, 15.8
5, 25.3
6, 35.9
7, 49.2
8, 64.1`

const LAYOUT: Partial<Layout> = {
  xaxis: { title: { text: 'x' }, gridcolor: '#ebe5d4', zerolinecolor: '#d9d2bf' },
  yaxis: { title: { text: 'y' }, gridcolor: '#ebe5d4', zerolinecolor: '#d9d2bf' },
}

/** 한 줄에 "x, y" (또는 공백·탭 구분)로 적힌 점들을 해석한다. */
export function parsePairs(text: string): { points: [number, number][]; errors: string[] } {
  const points: [number, number][] = []
  const errors: string[] = []
  text.split('\n').map(l => l.trim()).filter(Boolean).forEach((line, i) => {
    const parts = line.split(/[,\s\t]+/).filter(Boolean)
    if (parts.length !== 2) {
      errors.push(`${i + 1}번째 줄: x와 y 두 값을 적으세요 (예: 3, 9.2)`)
      return
    }
    const x = Number(parts[0])
    const y = Number(parts[1])
    if (!Number.isFinite(x) || !Number.isFinite(y)) {
      errors.push(`${i + 1}번째 줄: 숫자가 아닙니다`)
      return
    }
    points.push([x, y])
  })
  return { points, errors }
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-md bg-paper px-3 py-2">
      <div className="text-[11px] text-ink-3">{label}</div>
      <div className="font-mono text-lg font-semibold num">{value}</div>
    </div>
  )
}

export default function RegressionPanel() {
  const [text, setText] = useState(SAMPLE)
  const [degree, setDegree] = useState(3)
  const [guidance, setGuidance] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const [res, setRes] = useState<RegressionResult | null>(null)
  const [ran, setRan] = useState<[number, number][]>([])
  const parsed = useMemo(() => parsePairs(text), [text])

  async function run() {
    if (parsed.errors.length) {
      setErr(parsed.errors.join('\n'))
      return
    }
    setBusy(true)
    setErr(null)
    try {
      const r = await api.regression(parsed.points, degree, guidance)
      setRes(r)
      setRan(parsed.points)
    } catch (e) {
      setErr(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  const chart = useMemo<Data[]>(() => {
    if (!res) return []
    const xs = ran.map(p => p[0])
    const lo = Math.min(...xs)
    const hi = Math.max(...xs)
    const grid = Array.from({ length: 120 }, (_, i) => lo + ((hi - lo) * i) / 119)
    const data: Data[] = [{
      x: xs, y: ran.map(p => p[1]), type: 'scatter', mode: 'markers', name: '관측값',
      marker: { color: INK, size: 8 },
    }]
    res.fits.forEach((f, idx) => {
      const c = f.coefficients
      data.push({
        x: grid,
        y: grid.map(x => c.reduce((acc, a) => acc * x + a, 0)),
        type: 'scatter', mode: 'lines', name: `${f.degree}차 적합`,
        line: { color: PALETTE[(idx + 1) % PALETTE.length], width: f.degree === res.best_by_adj_r2 ? 3 : 1.5 },
      })
    })
    return data
  }, [res, ran])

  const interp = res?.interpretation

  return (
    <div className="space-y-6">
      <Panel title="데이터 입력" kicker="(x, y) 쌍">
        <div className="grid gap-4 md:grid-cols-[1fr_200px]">
          <Field label="점들" hint="한 줄에 x, y 한 쌍씩. 최소 4개, 최대 200개. 쉼표나 공백으로 구분합니다.">
            <textarea className={inputCls} rows={9} value={text} onChange={e => setText(e.target.value)} />
          </Field>
          <div className="space-y-4">
            <Field label="최고 차수">
              <select className={inputCls} value={degree} onChange={e => setDegree(Number(e.target.value))}>
                <option value={1}>1차까지</option>
                <option value={2}>2차까지</option>
                <option value={3}>3차까지</option>
              </select>
            </Field>
            <Field label="AI 방향 힌트 (선택)">
              <textarea className={inputCls + ' font-sans'} rows={3} value={guidance} onChange={e => setGuidance(e.target.value)} placeholder="예: 오차가 큰 이유를 중심으로" />
            </Field>
            <div className="text-xs text-ink-3">인식된 점: {parsed.points.length}개</div>
          </div>
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button loading={busy} onClick={run} icon={<Play className="h-4 w-4" />}>오차 분석 실행</Button>
          <Button variant="ghost" onClick={() => setText(SAMPLE)}>예시 데이터 넣기</Button>
        </div>
        <div className="mt-4"><ErrorBox message={err} onClose={() => setErr(null)} /></div>
      </Panel>

      {res && interp && (
        <>
          <Notice>
            이 결과는 입력한 점에 대한 <b>근사</b>입니다. 증명이 아니며, 입력하지 않은 x 값에서도 성립한다는 보장은 없습니다.
          </Notice>

          <Panel title="결과 요약" kicker="Summary">
            <div className="grid gap-3 sm:grid-cols-3">
              <Stat label="수정 R² 기준 후보" value={`${res.best_by_adj_r2}차`} />
              <Stat label="AIC 기준 후보" value={`${res.best_by_aic}차`} />
              <Stat label="두 기준 일치" value={res.agreement ? '예' : '아니오'} />
            </div>
            {res.skipped.map(s => <div key={s.degree} className="mt-3"><Notice tone="warn">{s.reason}</Notice></div>)}
          </Panel>

          <Panel title="데이터와 적합 곡선" kicker="Fit">
            <Plot data={chart} layout={LAYOUT} height={320} />
          </Panel>

          <Panel title="함수별 오차 비교" kicker="Error comparison">
            <div className="overflow-x-auto">
              <table className="w-full min-w-[760px] text-sm num">
                <thead>
                  <tr className="border-b border-rule text-left text-[11px] text-ink-3">
                    <th className="py-2">차수</th>
                    <th>적합 식</th>
                    <th>RMSE</th>
                    <th>최대 오차</th>
                    <th>R²</th>
                    <th>수정 R²</th>
                    <th>AIC</th>
                    <th>예측구간 반폭</th>
                    <th>순위 (수정R² / AIC)</th>
                  </tr>
                </thead>
                <tbody>
                  {res.fits.map(f => (
                    <tr key={f.degree} className="border-b border-rule align-top">
                      <td className="py-2 font-medium">
                        {f.degree}차{f.degree === res.best_by_adj_r2 && <span className="ml-1 text-accent">★</span>}
                      </td>
                      <td className="max-w-xs overflow-x-auto py-2"><MathRenderer latex={f.latex} /></td>
                      <td className="font-mono">{f.rmse}</td>
                      <td className="font-mono">{f.max_abs_error}</td>
                      <td className="font-mono">{f.r2}</td>
                      <td className="font-mono">{f.adj_r2}</td>
                      <td className="font-mono">{f.aic}{f.exact_fit && <span className="ml-1 text-[10px] text-accent">완전적합</span>}</td>
                      <td className="font-mono">±{f.pi_half_width_mean}</td>
                      <td className="font-mono">{f.rank_adj_r2} / {f.rank_aic}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-xs text-ink-3">
              AIC는 작을수록, 수정 R²는 클수록 좋습니다. 일반 R²는 차수가 높을수록 항상 커지므로 후보 비교에는 쓰지 않습니다.
              ★ 표시는 수정 R² 기준 후보입니다. 예측구간 반폭은 95% 구간이 평균적으로 얼마나 넓은지를 보여 줍니다.
            </p>
          </Panel>

          <Panel title="AI 해석" kicker={interp.mode === 'ai' ? 'AI interpretation' : 'Rule-based interpretation'}>
            {interp.warnings.map(w => <div key={w} className="mb-3"><Notice tone="warn">{w}</Notice></div>)}
            <p className="text-sm leading-relaxed">{interp.summary}</p>
            <h4 className="mt-4 text-[11px] font-semibold uppercase tracking-wider text-ink-3">오차 범위</h4>
            <p className="mt-1 text-sm leading-relaxed text-ink-2">{interp.error_analysis}</p>
            <h4 className="mt-4 text-[11px] font-semibold uppercase tracking-wider text-ink-3">후보</h4>
            <ul className="mt-1 space-y-1 text-sm text-ink-2">
              {(interp.candidates ?? []).map(c => <li key={c.degree}><b className="text-ink">{c.degree}차</b> — {c.comment}</li>)}
            </ul>
            <h4 className="mt-4 text-[11px] font-semibold uppercase tracking-wider text-ink-3">검토 순서</h4>
            <p className="mt-1 text-sm leading-relaxed text-ink-2">{interp.recommendation}</p>
            {(interp.caveats ?? []).length > 0 && (
              <ul className="mt-4 list-disc space-y-1 border-t border-rule pt-3 pl-5 text-xs text-ink-3">
                {(interp.caveats ?? []).map(c => <li key={c}>{c}</li>)}
              </ul>
            )}
          </Panel>
        </>
      )}
    </div>
  )
}
