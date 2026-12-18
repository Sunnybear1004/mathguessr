import katex from 'katex'
import { useMemo } from 'react'

/** LaTeX 수식 하나를 안전하게 렌더링한다 (trust: false, 오류 시 원문 표시). */
export function MathRenderer({ latex, display = false, className = '' }: { latex: string; display?: boolean; className?: string }) {
  const html = useMemo(() => {
    if (!latex) return ''
    try {
      return katex.renderToString(latex, { displayMode: display, throwOnError: false, trust: false, strict: 'ignore' })
    } catch {
      return null
    }
  }, [latex, display])
  if (html === null) return <code className="font-mono text-sm">{latex}</code>
  return <span className={className} dangerouslySetInnerHTML={{ __html: html }} />
}

/** 문장 안의 $...$ / $$...$$ 구간만 수식으로 렌더링한다. */
export function MathText({ text, className = '' }: { text: string; className?: string }) {
  const parts = useMemo(() => {
    const out: { math: boolean; display: boolean; s: string }[] = []
    const re = /\$\$([^$]+)\$\$|\$([^$\n]+)\$/g
    let last = 0
    let m: RegExpExecArray | null
    while ((m = re.exec(text ?? ''))) {
      if (m.index > last) out.push({ math: false, display: false, s: text.slice(last, m.index) })
      out.push({ math: true, display: Boolean(m[1]), s: m[1] ?? m[2] })
      last = m.index + m[0].length
    }
    if (last < (text ?? '').length) out.push({ math: false, display: false, s: text.slice(last) })
    return out
  }, [text])
  return (
    <span className={className}>
      {parts.map((p, i) => (p.math ? <MathRenderer key={i} latex={p.s} display={p.display} /> : <span key={i}>{p.s}</span>))}
    </span>
  )
}
