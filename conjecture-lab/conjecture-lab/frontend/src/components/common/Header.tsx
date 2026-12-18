import { Bot, Cpu, Plus, Save } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { errorMessage } from '../../services/api'
import { autoTitle, useLab } from '../../state/LabContext'
import { Logo } from './Sidebar'
import { Button, StatusBadge } from './ui'

export function Header() {
  const { session, health, healthError, update, reset, save, status } = useLab()
  const nav = useNavigate()
  const [saving, setSaving] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)
  const hasWork = Boolean(session.analysis || session.conjectures.length || session.topic)

  async function onSave() {
    setSaving(true)
    setMsg(null)
    try {
      await save()
      setMsg('저장됨')
    } catch (e) {
      setMsg(errorMessage(e))
    } finally {
      setSaving(false)
      setTimeout(() => setMsg(null), 4000)
    }
  }

  function onNew() {
    if (session.dirty && hasWork && !window.confirm('저장하지 않은 탐구가 있습니다. 새 탐구를 시작할까요?')) return
    reset()
    nav('/pattern')
  }

  return (
    <header className="no-print sticky top-0 z-20 border-b border-rule bg-paper/90 backdrop-blur">
      <div className="flex flex-wrap items-center gap-3 px-4 py-3 md:px-8">
        <div className="lg:hidden"><Logo compact /></div>
        <input
          value={session.title}
          onChange={e => update({ title: e.target.value })}
          placeholder={hasWork ? autoTitle(session) : '탐구 제목'}
          aria-label="탐구 제목"
          className="min-w-0 flex-1 bg-transparent font-display text-lg font-semibold outline-none placeholder:text-ink-3"
        />
        {session.selectedId && <StatusBadge status={status} />}
        <span
          className={`hidden items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] sm:inline-flex ${
            healthError ? 'border-refuted/40 text-refuted' : health?.ai_enabled ? 'border-proven/30 text-proven' : 'border-rule text-ink-3'
          }`}
          title={healthError ?? (health?.ai_enabled ? `${health.ai_provider} · ${health.ai_model}` : 'LLM_API_KEY가 없어 규칙 기반 생성기를 사용합니다')}
        >
          {health?.ai_enabled ? <Bot className="h-3.5 w-3.5" /> : <Cpu className="h-3.5 w-3.5" />}
          {healthError ? '서버 연결 안 됨' : health ? (health.ai_enabled ? 'AI 연결됨' : '오프라인 모드') : '연결 중…'}
        </span>
        {msg && <span className="text-xs text-ink-2">{msg}</span>}
        <Button variant="ghost" icon={<Plus className="h-4 w-4" />} onClick={onNew}>새 탐구</Button>
        <Button icon={<Save className="h-4 w-4" />} onClick={onSave} loading={saving} disabled={!hasWork}>
          {session.researchId ? '저장' : '기록에 저장'}
        </Button>
      </div>
    </header>
  )
}
