import { BookOpenCheck, FlaskConical, LayoutGrid, Lightbulb, Microscope, Sigma, TrendingUp } from 'lucide-react'
import { NavLink } from 'react-router-dom'
import { useLab } from '../../state/LabContext'

export const NAV = [
  { to: '/', label: 'Dashboard', ko: '대시보드', Icon: LayoutGrid, step: '00' },
  { to: '/pattern', label: 'Pattern Lab', ko: '패턴 발견', Icon: Microscope, step: '01' },
  { to: '/regression', label: 'Regression Lab', ko: '오차·회귀', Icon: TrendingUp, step: '01b' },
  { to: '/conjecture', label: 'Conjecture Lab', ko: '추측 생성', Icon: Lightbulb, step: '02' },
  { to: '/verify', label: 'Verification', ko: '검증 실험', Icon: FlaskConical, step: '03' },
  { to: '/explore', label: 'Math Explorer', ko: '원리 탐구', Icon: Sigma, step: '04' },
  { to: '/research', label: 'My Research', ko: '탐구 기록', Icon: BookOpenCheck, step: '05' },
]

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-2.5">
      <div className="relative grid h-9 w-9 place-items-center rounded-md bg-ink font-display text-xl text-paper">
        ∃<span className="absolute -right-1 -top-1 h-2.5 w-2.5 rounded-full bg-accent" />
      </div>
      {!compact && (
        <div className="leading-none">
          <div className="font-display text-[17px] font-bold tracking-tight">CONJECTURE</div>
          <div className="font-mono text-[10px] tracking-[0.42em] text-ink-3">LAB</div>
        </div>
      )}
    </div>
  )
}

export function Sidebar() {
  const { session } = useLab()
  const done: Record<string, boolean> = {
    '/pattern': Boolean(session.analysis),
    '/conjecture': session.conjectures.length > 0,
    '/verify': Boolean(session.verification),
    '/explore': Boolean(session.explanation),
    '/research': Boolean(session.researchId),
  }
  return (
    <aside className="no-print sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-rule bg-paper/95 px-4 py-6 lg:flex">
      <NavLink to="/"><Logo /></NavLink>
      <nav className="mt-10 flex flex-col gap-1">
        {NAV.map(({ to, label, ko, Icon, step }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `group flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition ${isActive ? 'bg-ink text-paper' : 'text-ink-2 hover:bg-paper-2'}`
            }
          >
            <span className="w-5 font-mono text-[10px] opacity-60">{step}</span>
            <Icon className="h-4 w-4" />
            <span className="flex-1">
              <span className="block font-medium leading-tight">{label}</span>
              <span className="block text-[11px] opacity-70">{ko}</span>
            </span>
            {done[to] && <span className="h-1.5 w-1.5 rounded-full bg-accent" aria-label="완료" />}
          </NavLink>
        ))}
      </nav>
      <div className="mt-auto border-t border-rule pt-4 font-mono text-[10px] leading-relaxed tracking-wider text-ink-3">
        DISCOVER.<br />CONJECTURE.<br />VERIFY.<br />UNDERSTAND.
      </div>
    </aside>
  )
}

export function MobileNav() {
  return (
    <nav className="no-print flex gap-1 overflow-x-auto border-b border-rule bg-paper px-3 py-2 lg:hidden">
      {NAV.map(({ to, ko, Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === '/'}
          className={({ isActive }) => `flex shrink-0 items-center gap-1.5 rounded-md px-3 py-1.5 text-xs ${isActive ? 'bg-ink text-paper' : 'text-ink-2'}`}
        >
          <Icon className="h-3.5 w-3.5" />
          {ko}
        </NavLink>
      ))}
    </nav>
  )
}
