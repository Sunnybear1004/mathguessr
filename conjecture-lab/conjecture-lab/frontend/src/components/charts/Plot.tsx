import { useEffect, useRef, useState } from 'react'
import type { Data, Layout } from 'plotly.js-dist-min'

type PlotlyModule = typeof import('plotly.js-dist-min')
let plotlyPromise: Promise<PlotlyModule> | null = null
const loadPlotly = () => (plotlyPromise ??= import('plotly.js-dist-min').then(m => (m as unknown as { default: PlotlyModule }).default ?? m))

export const INK = '#1b1f2a'
export const ACCENT = '#d6452b'
export const PALETTE = ['#1b1f2a', '#d6452b', '#1f5f99', '#1f7a4d', '#a06a12', '#6b4fa0']

export function baseLayout(extra: Partial<Layout> = {}): Partial<Layout> {
  return {
    margin: { l: 52, r: 16, t: 12, b: 44 },
    paper_bgcolor: 'rgba(0,0,0,0)',
    plot_bgcolor: 'rgba(0,0,0,0)',
    font: { family: 'IBM Plex Mono, monospace', size: 11, color: '#474c5a' },
    xaxis: { gridcolor: '#ebe5d4', zerolinecolor: '#d9d2bf', linecolor: '#d9d2bf', title: { text: 'n' } },
    yaxis: { gridcolor: '#ebe5d4', zerolinecolor: '#d9d2bf', linecolor: '#d9d2bf' },
    legend: { orientation: 'h', y: -0.22, x: 0 },
    hovermode: 'closest',
    ...extra,
  }
}

/** Plotly.js 를 필요할 때만 불러오는 얇은 래퍼. */
export function Plot({ data, layout, height = 300 }: { data: Data[]; layout?: Partial<Layout>; height?: number }) {
  const ref = useRef<HTMLDivElement>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    let alive = true
    const el = ref.current
    loadPlotly()
      .then(P => {
        if (!alive || !el) return
        P.react(el, data, { ...baseLayout(), ...layout, height }, { displaylogo: false, responsive: true, modeBarButtonsToRemove: ['lasso2d', 'select2d'] })
      })
      .catch(() => setFailed(true))
    return () => { alive = false }
  }, [data, layout, height])
  useEffect(() => {
    const el = ref.current
    return () => { if (el) loadPlotly().then(P => P.purge(el)).catch(() => {}) }
  }, [])
  if (failed) return <div className="text-sm text-ink-3">그래프를 불러오지 못했습니다.</div>
  return <div ref={ref} style={{ minHeight: height }} className="w-full" />
}
