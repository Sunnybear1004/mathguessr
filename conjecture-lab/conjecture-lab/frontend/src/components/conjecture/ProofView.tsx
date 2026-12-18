import { AlertCircle, BadgeCheck, PenLine } from 'lucide-react'
import type { EngineProof, ProofStep } from '../../types'
import { MathRenderer, MathText } from '../common/MathRenderer'

export function ProofSteps({ steps }: { steps: ProofStep[] }) {
  return (
    <ol className="space-y-3">
      {steps.map((s, i) => (
        <li key={i} className="grid grid-cols-[28px_1fr] gap-3">
          <span className="grid h-7 w-7 place-items-center rounded-full border border-rule font-mono text-xs text-ink-2">{i + 1}</span>
          <div className="min-w-0">
            {s.label && <div className="text-sm font-medium">{s.label}</div>}
            {s.latex && <div className="overflow-x-auto"><MathRenderer latex={s.latex} display /></div>}
            {s.justification && (
              <p className="text-sm text-ink-2">
                <MathText text={s.justification} />
                {s.uncertain && <span className="ml-2 inline-flex items-center gap-1 rounded bg-accent-soft px-1.5 text-[11px] text-accent"><AlertCircle className="h-3 w-3" />검토 필요</span>}
              </p>
            )}
          </div>
        </li>
      ))}
    </ol>
  )
}

export function EngineProofView({ proof }: { proof: EngineProof }) {
  return (
    <div className="rounded-lg border border-proven/40 bg-proven-soft/50 p-4">
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <BadgeCheck className="h-5 w-5 text-proven" />
        <span className="font-semibold text-proven">엔진이 확인한 증명</span>
        <span className="text-sm text-ink-2">· {proof.method}</span>
      </div>
      <ProofSteps steps={proof.steps} />
      {(proof.conclusion || proof.note) && <p className="mt-3 text-sm text-ink">{proof.conclusion ?? proof.note}</p>}
      {proof.alternative && (
        <details className="mt-4 rounded-md border border-rule bg-card p-3">
          <summary className="cursor-pointer text-sm font-medium">다른 증명: {proof.alternative.method}</summary>
          <div className="mt-3"><ProofSteps steps={proof.alternative.steps} /></div>
          {proof.alternative.conclusion && <p className="mt-2 text-sm">{proof.alternative.conclusion}</p>}
        </details>
      )}
    </div>
  )
}

export function DraftProofHeader({ kind }: { kind: 'ai_draft' | 'refuted' | 'not_available' }) {
  const meta = {
    ai_draft: { cls: 'border-accent/40 bg-accent-soft/60 text-accent', t: 'AI가 작성한 증명 초안 — 엔진이 확인하지 않았습니다. 각 단계를 직접 검토하세요.' },
    refuted: { cls: 'border-refuted/40 bg-refuted-soft text-refuted', t: '반례가 있으므로 이 명제는 거짓입니다.' },
    not_available: { cls: 'border-rule bg-paper text-ink-2', t: '자동 증명을 만들 수 없는 형태입니다.' },
  }[kind]
  return (
    <div className={`mb-3 flex items-start gap-2 rounded-md border px-3 py-2 text-sm ${meta.cls}`}>
      <PenLine className="mt-0.5 h-4 w-4 shrink-0" />{meta.t}
    </div>
  )
}
