import { useMemo, useState } from 'react'
import type { Data } from 'plotly.js-dist-min'
import type { PatternAnalysis } from '../../types'
import { ACCENT, INK, Plot } from './Plot'

export function SequenceChart({ analysis }: { analysis: PatternAnalysis }) {
  const [log, setLog] = useState(false)
  const [showSum, setShowSum] = useState(false)
  const canLog = analysis.terms.every(t => (t.float ?? 0) > 0)
  const data = useMemo<Data[]>(() => {
    const xs = analysis.terms.map(t => t.n)
    const out: Data[] = [{
      x: xs, y: analysis.terms.map(t => t.float), type: 'scatter', mode: 'lines+markers', name: 'a(n)',
      line: { color: INK, width: 1.5 }, marker: { color: INK, size: 7 },
      text: analysis.terms.map(t => t.value), hovertemplate: 'a(%{x}) = %{text}<extra></extra>',
    }]
    const ps = analysis.number_theory?.partial_sums
    if (showSum && ps) {
      out.push({
        x: xs, y: ps.map(Number), type: 'scatter', mode: 'lines+markers', name: 'S(n) 부분합',
        line: { color: ACCENT, width: 1.5, dash: 'dot' }, marker: { color: ACCENT, size: 6, symbol: 'diamond' },
      })
    }
    return out
  }, [analysis, showSum])
  return (
    <div>
      <div className="mb-2 flex gap-4 text-xs text-ink-2">
        <label className={`flex items-center gap-1.5 ${canLog ? '' : 'opacity-40'}`}>
          <input type="checkbox" disabled={!canLog} checked={log && canLog} onChange={e => setLog(e.target.checked)} /> 로그 척도
        </label>
        {analysis.number_theory?.partial_sums && (
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={showSum} onChange={e => setShowSum(e.target.checked)} /> 부분합 함께 보기
          </label>
        )}
      </div>
      <Plot data={data} layout={{ yaxis: { type: log && canLog ? 'log' : 'linear', gridcolor: '#ebe5d4', title: { text: 'a(n)' } } }} />
    </div>
  )
}
