import axios, { AxiosError } from 'axios'
import type {
  Conjecture, Explanation, GenerateResult, Health, PatternAnalysis, PatternOptions,
  ResearchRecord, ResearchSummary, SequenceInput, VerificationResult, RegressionResult,
} from '../types'

// API 키는 프론트엔드에 없다. 모든 AI 호출은 백엔드를 거친다.
const http = axios.create({ baseURL: import.meta.env.VITE_API_URL ?? '', timeout: 240_000 })

export function errorMessage(err: unknown): string {
  const e = err as AxiosError<{ detail?: unknown }>
  const detail = e?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((d: { loc?: string[]; msg?: string }) => `${(d.loc ?? []).slice(1).join('.')}: ${d.msg}`).join(' / ')
  }
  if (e?.code === 'ECONNABORTED') return '서버 응답 시간이 초과되었습니다.'
  if (e?.request && !e.response) return '백엔드 서버(포트 8000)에 연결할 수 없습니다. 서버가 실행 중인지 확인하세요.'
  return (err as Error)?.message ?? '알 수 없는 오류'
}

export const api = {
  health: () => http.get<Health>('/api/health').then(r => r.data),
  syntax: () => http.get<Record<string, unknown>>('/api/pattern/syntax').then(r => r.data),
  analyze: (input: SequenceInput, options: PatternOptions) =>
    http.post<PatternAnalysis>('/api/pattern/analyze', { input, options }).then(r => r.data),
  generate: (input: SequenceInput | null, topic?: string, guidance = '') =>
    http.post<GenerateResult>('/api/conjecture/generate', { input, topic: topic || null, guidance }).then(r => r.data),
  validate: (expression: string, input: SequenceInput | null) =>
    http.post<{ ok: boolean; latex: string }>('/api/conjecture/validate', { expression, input }).then(r => r.data),
  verify: (statement: string, input: SequenceInput | null, start: number, end: number, max_counterexamples = 10) =>
    http.post<VerificationResult>('/api/conjecture/verify', { statement, input, start, end, max_counterexamples }).then(r => r.data),
  explain: (conjecture: Conjecture, verification: VerificationResult | null, input: SequenceInput | null) =>
    http.post<Explanation>('/api/math/explain', { conjecture, verification, input }).then(r => r.data),
  listResearch: (q = '') => http.get<ResearchSummary[]>('/api/research', { params: { q } }).then(r => r.data),
  getResearch: (id: number) => http.get<ResearchRecord>(`/api/research/${id}`).then(r => r.data),
  createResearch: (body: Omit<ResearchRecord, 'id' | 'created_at' | 'updated_at'>) =>
    http.post<ResearchRecord>('/api/research', body).then(r => r.data),
  updateResearch: (id: number, body: Partial<ResearchRecord>) =>
    http.put<ResearchRecord>(`/api/research/${id}`, body).then(r => r.data),
  deleteResearch: (id: number) => http.delete(`/api/research/${id}`),
  regression: (points: [number, number][], max_degree: number, guidance = '') =>
    http.post<RegressionResult>('/api/pattern/regression', { points, max_degree, guidance }).then(r => r.data),
  reportUrl: (id: number) => `${import.meta.env.VITE_API_URL ?? ''}/api/research/${id}/report`,
}
