import { useMemo } from 'react'
import type { Data, Layout } from 'plotly.js-dist-min'
import type { VerificationResult } from '../../types'
import { ACCENT, INK, Plot } from './Plot'

const BLUE = '#1f5f99'

export function VerificationChart({ result }: { result: VerificationResult }) {
  const data = useMemo<Data[]>(() => {
    const s = result.series
    const bad = s.filter(p => !p.ok)
    if (result.relation === null) {
      // 술어: 각 n에서 참/거짓
      return [
        { x: s.filter(p => p.ok).map(p => p.n), y: s.filter(p => p.ok).map(() => 1), type: 'scatter', mode: 'markers', name: '성립', marker: { color: BLUE, size: 6 } },
        { x: bad.map(p => p.n), y: bad.map(() => 0), type: 'scatter', mode: 'markers', name: '반례', marker: { color: ACCENT, size: 10, symbol: 'x' } },
      ]
    }
    return [
      { x: s.map(p => p.n), y: s.map(p => p.lhs), type: 'scatter', mode: 'lines+markers', name: '좌변', line: { color: INK, width: 1.5 }, marker: { size: 5 } },
      { x: s.map(p => p.n), y: s.map(p => p.rhs), type: 'scatter', mode: 'lines', name: '우변', line: { color: BLUE, width: 2, dash: 'dash' } },
      { x: bad.map(p => p.n), y: bad.map(p => p.lhs), type: 'scatter', mode: 'markers', name: '반례', marker: { color: ACCENT, size: 11, symbol: 'x' } },
    ]
  }, [result])
  const layout: Partial<Layout> = result.relation === null
    ? { yaxis: { tickvals: [0, 1], ticktext: ['거짓', '참'], range: [-0.5, 1.5] as [number, number], gridcolor: '#ebe5d4' } }
    : { yaxis: { gridcolor: '#ebe5d4', type: (result.series.every(p => (p.lhs ?? 0) > 0 && (p.rhs ?? 1) > 0) && result.series.length > 30 ? 'log' : 'linear') as 'log' | 'linear' } }
  return <Plot data={data} layout={layout} height={300} />
}

export function BarChart({ labels, values, xTitle, yTitle }: { labels: string[]; values: number[]; xTitle: string; yTitle: string }) {
  const data = useMemo<Data[]>(() => [{ x: labels, y: values, type: 'bar', marker: { color: INK } }], [labels, values])
  return <Plot data={data} height={240} layout={{ xaxis: { title: { text: xTitle }, type: 'category' }, yaxis: { title: { text: yTitle }, gridcolor: '#ebe5d4' } }} />
}
