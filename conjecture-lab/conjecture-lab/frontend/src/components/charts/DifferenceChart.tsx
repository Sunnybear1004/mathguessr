import { useMemo } from 'react'
import type { Data } from 'plotly.js-dist-min'
import { PALETTE, Plot } from './Plot'

/** 차분표의 각 단계를 선으로 그려 '평평해지는 단계'를 눈으로 확인하게 한다. */
export function DifferenceChart({ table, start, constantLevel }: { table: string[][]; start: number; constantLevel: number | null }) {
  const data = useMemo<Data[]>(() => {
    const maxLv = Math.min(table.length - 1, (constantLevel ?? 4) + 1, 5)
    return table.slice(1, maxLv + 1).map((row, i) => ({
      x: row.map((_, t) => start + t),
      y: row.map(v => Number(toNumber(v))),
      type: 'scatter',
      mode: 'lines+markers',
      name: `Δ${sup(i + 1)}`,
      line: { color: PALETTE[(i + 1) % PALETTE.length], width: i + 1 === constantLevel ? 3 : 1.5 },
      marker: { size: 6 },
    }))
  }, [table, start, constantLevel])
  return <Plot data={data} height={260} layout={{ yaxis: { gridcolor: '#ebe5d4', title: { text: '차분 값' } } }} />
}

function toNumber(s: string): number {
  if (s.includes('/')) {
    const [a, b] = s.split('/').map(Number)
    return a / b
  }
  return Number(s)
}

export function sup(k: number): string {
  const m = '⁰¹²³⁴⁵⁶⁷⁸⁹'
  return k === 1 ? '' : String(k).split('').map(d => m[Number(d)]).join('')
}
