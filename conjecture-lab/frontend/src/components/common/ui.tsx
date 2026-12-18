import { AlertTriangle, CheckCircle2, CircleDashed, FlaskConical, Loader2, XCircle } from 'lucide-react'
import type { ButtonHTMLAttributes, ReactNode } from 'react'
import type { Status } from '../../types'

export function Button({
  variant = 'primary', loading = false, icon, children, className = '', ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'ghost' | 'accent' | 'danger'; loading?: boolean; icon?: ReactNode }) {
  const styles = {
    primary: 'bg-ink text-paper hover:bg-ink-2',
    accent: 'bg-accent text-white hover:brightness-110',
    ghost: 'bg-transparent text-ink border border-rule hover:bg-paper-2',
    danger: 'bg-transparent text-refuted border border-refuted/40 hover:bg-refuted-soft',
  }[variant]
  return (
    <button
      {...rest}
      disabled={rest.disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-md px-4 py-2 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50 ${styles} ${className}`}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : icon}
      {children}
    </button>
  )
}

export function Panel({ title, kicker, actions, children, className = '' }: { title?: ReactNode; kicker?: string; actions?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-lg border border-rule bg-card p-5 shadow-[0_1px_0_rgba(27,31,42,0.04)] ${className}`}>
      {(title || actions) && (
        <header className="mb-4 flex flex-wrap items-start justify-between gap-3">
          <div>
            {kicker && <div className="font-mono text-[11px] uppercase tracking-[0.18em] text-accent">{kicker}</div>}
            {title && <h2 className="font-display text-lg font-semibold leading-tight">{title}</h2>}
          </div>
          {actions}
        </header>
      )}
      {children}
    </section>
  )
}

export const STATUS_META: Record<Status, { label: string; desc: string; cls: string; Icon: typeof CheckCircle2 }> = {
  PROVEN: { label: 'PROVEN', desc: '엄밀한 증명 확인', cls: 'bg-proven-soft text-proven border-proven/30', Icon: CheckCircle2 },
  SUPPORTED: { label: 'SUPPORTED', desc: '지정 범위에서 성립 · 증명 아님', cls: 'bg-supported-soft text-supported border-supported/30', Icon: FlaskConical },
  REFUTED: { label: 'REFUTED', desc: '반례 발견', cls: 'bg-refuted-soft text-refuted border-refuted/30', Icon: XCircle },
  UNVERIFIED: { label: 'UNVERIFIED', desc: '검증되지 않음', cls: 'bg-unverified-soft text-unverified border-unverified/30', Icon: CircleDashed },
}

export function StatusBadge({ status, size = 'sm', withDesc = false }: { status: Status; size?: 'sm' | 'lg'; withDesc?: boolean }) {
  const m = STATUS_META[status] ?? STATUS_META.UNVERIFIED
  const big = size === 'lg'
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border font-mono font-semibold tracking-wider ${m.cls} ${big ? 'px-4 py-1.5 text-sm' : 'px-2.5 py-0.5 text-[11px]'}`} title={m.desc}>
      <m.Icon className={big ? 'h-4 w-4' : 'h-3.5 w-3.5'} />
      {m.label}
      {withDesc && <span className="font-sans font-normal tracking-normal opacity-80">· {m.desc}</span>}
    </span>
  )
}

export function ErrorBox({ message, onClose }: { message: string | null; onClose?: () => void }) {
  if (!message) return null
  return (
    <div role="alert" className="flex items-start gap-3 rounded-md border border-refuted/30 bg-refuted-soft px-4 py-3 text-sm text-refuted">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <div className="flex-1 whitespace-pre-wrap">{message}</div>
      {onClose && <button onClick={onClose} className="text-xs underline">닫기</button>}
    </div>
  )
}

export function Notice({ children, tone = 'info' }: { children: ReactNode; tone?: 'info' | 'warn' }) {
  const cls = tone === 'warn' ? 'border-accent/30 bg-accent-soft text-ink' : 'border-supported/20 bg-supported-soft/60 text-ink-2'
  return <div className={`rounded-md border px-4 py-2.5 text-sm ${cls}`}>{children}</div>
}

export function Empty({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-rule bg-card/60 px-6 py-16 text-center">
      <div className="font-display text-xl text-ink">{title}</div>
      {children && <div className="mt-2 max-w-md text-sm text-ink-2">{children}</div>}
      {action && <div className="mt-6">{action}</div>}
    </div>
  )
}

export function Chip({ children }: { children: ReactNode }) {
  return <span className="inline-block rounded border border-rule bg-paper px-2 py-0.5 text-xs text-ink-2">{children}</span>
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-medium text-ink-2">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-[11px] text-ink-3">{hint}</span>}
    </label>
  )
}

export const inputCls =
  'w-full rounded-md border border-rule bg-paper/50 px-3 py-2 font-mono text-sm text-ink outline-none transition focus:border-ink focus:bg-white'

export function PageTitle({ step, title, subtitle }: { step: string; title: string; subtitle: string }) {
  return (
    <div className="mb-6">
      <div className="font-mono text-xs uppercase tracking-[0.22em] text-accent">{step}</div>
      <h1 className="mt-1 font-display text-3xl font-semibold tracking-tight md:text-4xl">{title}</h1>
      <p className="mt-2 max-w-2xl text-sm text-ink-2">{subtitle}</p>
    </div>
  )
}
