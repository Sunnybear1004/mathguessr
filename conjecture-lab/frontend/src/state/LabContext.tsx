import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, errorMessage } from '../services/api'
import type {
  Conjecture, Explanation, Health, PatternAnalysis, ResearchRecord, SequenceInput, Status, VerificationResult,
} from '../types'

export const DEFAULT_INPUT: SequenceInput = {
  kind: 'terms', text: '1, 4, 9, 16, 25, 36, 49', start: 1, count: 15, initial: '1, 1', range_start: 1, range_end: 1000,
}

export interface LabSession {
  researchId: number | null
  title: string
  notes: string
  input: SequenceInput | null
  topic: string
  analysis: PatternAnalysis | null
  conjectures: Conjecture[]
  generationMode: 'ai' | 'offline' | null
  generationWarnings: string[]
  selectedId: string | null
  verification: VerificationResult | null
  explanation: Explanation | null
  dirty: boolean
}

const EMPTY: LabSession = {
  researchId: null, title: '', notes: '', input: null, topic: '', analysis: null, conjectures: [],
  generationMode: null, generationWarnings: [], selectedId: null, verification: null, explanation: null, dirty: false,
}

const STORAGE_KEY = 'conjecture-lab-session-v1'

function loadSession(): LabSession {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw) return { ...EMPTY, ...JSON.parse(raw) }
  } catch { /* 저장소를 쓸 수 없으면 빈 세션 */ }
  return EMPTY
}

interface Ctx {
  session: LabSession
  health: Health | null
  healthError: string | null
  update: (patch: Partial<LabSession>) => void
  reset: () => void
  selected: Conjecture | null
  status: Status
  save: () => Promise<ResearchRecord>
  load: (r: ResearchRecord) => void
}

const LabContext = createContext<Ctx | null>(null)

export function LabProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<LabSession>(loadSession)
  const [health, setHealth] = useState<Health | null>(null)
  const [healthError, setHealthError] = useState<string | null>(null)

  useEffect(() => {
    api.health().then(setHealth).catch(e => setHealthError(errorMessage(e)))
  }, [])

  useEffect(() => {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(session)) } catch { /* 무시 */ }
  }, [session])

  const update = useCallback((patch: Partial<LabSession>) => {
    setSession(s => ({ ...s, ...patch, dirty: true }))
  }, [])
  const reset = useCallback(() => setSession(EMPTY), [])

  const selected = useMemo(
    () => session.conjectures.find(c => c.id === session.selectedId) ?? null,
    [session.conjectures, session.selectedId],
  )
  const status: Status = session.verification?.status ?? selected?.precheck?.status ?? 'UNVERIFIED'

  const save = useCallback(async () => {
    const s = session
    const title = s.title.trim() || autoTitle(s)
    const body = {
      title,
      input_data: s.input ? { ...s.input, topic: s.topic } : { topic: s.topic },
      analysis: s.analysis,
      conjectures: s.conjectures,
      selected_conjecture_id: s.selectedId,
      verification: s.verification,
      explanation: s.explanation,
      notes: s.notes,
      status,
    }
    const rec = s.researchId ? await api.updateResearch(s.researchId, body) : await api.createResearch(body)
    setSession(cur => ({ ...cur, researchId: rec.id, title: rec.title, dirty: false }))
    return rec
  }, [session, status])

  const load = useCallback((r: ResearchRecord) => {
    const { topic, ...rest } = r.input_data ?? {}
    const hasInput = rest && typeof rest.kind === 'string'
    setSession({
      ...EMPTY,
      researchId: r.id,
      title: r.title,
      notes: r.notes,
      input: hasInput ? { ...DEFAULT_INPUT, ...rest } as SequenceInput : null,
      topic: topic ?? '',
      analysis: r.analysis,
      conjectures: r.conjectures ?? [],
      selectedId: r.selected_conjecture_id,
      verification: r.verification,
      explanation: r.explanation,
      dirty: false,
    })
  }, [])

  return (
    <LabContext.Provider value={{ session, health, healthError, update, reset, selected, status, save, load }}>
      {children}
    </LabContext.Provider>
  )
}

export function autoTitle(s: LabSession): string {
  if (s.input) {
    const i = s.input
    if (i.kind === 'range') return `정수 ${i.range_start}~${i.range_end} 탐구`
    const t = i.text.length > 30 ? i.text.slice(0, 30) + '…' : i.text
    return `${t} 탐구`
  }
  return s.topic ? s.topic.slice(0, 40) : '새 탐구'
}

export function useLab() {
  const ctx = useContext(LabContext)
  if (!ctx) throw new Error('LabProvider 밖에서 useLab을 사용할 수 없습니다.')
  return ctx
}
