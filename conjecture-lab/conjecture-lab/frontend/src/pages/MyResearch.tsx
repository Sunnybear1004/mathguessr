import { Download, FileText, FolderOpen, Printer, Save, Search, Trash2 } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { MathRenderer, MathText } from '../components/common/MathRenderer'
import { Button, Empty, ErrorBox, Field, PageTitle, Panel, StatusBadge, inputCls } from '../components/common/ui'
import { EngineProofView, ProofSteps } from '../components/conjecture/ProofView'
import { api, errorMessage } from '../services/api'
import { useLab } from '../state/LabContext'
import type { ResearchRecord, ResearchSummary } from '../types'

const KIND_KO: Record<string, string> = { terms: '수열 직접 입력', formula: '일반항', recurrence: '점화식', range: '정수 범위' }

function fmtDate(s: string) {
  try { return new Date(s).toLocaleString('ko-KR', { dateStyle: 'medium', timeStyle: 'short' }) } catch { return s }
}

export default function MyResearch() {
  const { load, session } = useLab()
  const nav = useNavigate()
  const [q, setQ] = useState('')
  const [list, setList] = useState<ResearchSummary[] | null>(null)
  const [cur, setCur] = useState<ResearchRecord | null>(null)
  const [edit, setEdit] = useState({ title: '', notes: '' })
  const [err, setErr] = useState<string | null>(null)
  const [busy, setBusy] = useState<string | null>(null)

  const refresh = useCallback(async (query = q) => {
    try { setList(await api.listResearch(query)) } catch (e) { setErr(errorMessage(e)); setList([]) }
  }, [q])

  useEffect(() => { refresh('') }, []) // eslint-disable-line react-hooks/exhaustive-deps

  async function open(id: number) {
    setErr(null)
    try {
      const r = await api.getResearch(id)
      setCur(r)
      setEdit({ title: r.title, notes: r.notes })
    } catch (e) { setErr(errorMessage(e)) }
  }

  async function saveEdit() {
    if (!cur) return
    setBusy('save')
    try {
      const r = await api.updateResearch(cur.id, edit)
      setCur(r)
      refresh()
    } catch (e) { setErr(errorMessage(e)) } finally { setBusy(null) }
  }

  async function remove() {
    if (!cur || !window.confirm(`‘${cur.title}’ 탐구를 삭제할까요? 되돌릴 수 없습니다.`)) return
    setBusy('delete')
    try {
      await api.deleteResearch(cur.id)
      setCur(null)
      refresh()
    } catch (e) { setErr(errorMessage(e)) } finally { setBusy(null) }
  }

  function continueWork() {
    if (!cur) return
    if (session.dirty && session.researchId !== cur.id && (session.analysis || session.conjectures.length) && !window.confirm('현재 작업 중인 탐구가 저장되지 않았습니다. 불러올까요?')) return
    load(cur)
    nav(cur.selected_conjecture_id ? '/verify' : '/conjecture')
  }

  async function downloadMd() {
    if (!cur) return
    setBusy('md')
    try {
      const res = await fetch(api.reportUrl(cur.id))
      if (!res.ok) throw new Error('보고서를 만들지 못했습니다.')
      const blob = new Blob([await res.text()], { type: 'text/markdown;charset=utf-8' })
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `${cur.title.replace(/[^\p{L}\p{N} _.-]/gu, '').trim() || 'research'}.md`
      a.click()
      URL.revokeObjectURL(a.href)
    } catch (e) { setErr(errorMessage(e)) } finally { setBusy(null) }
  }

  const sel = cur?.conjectures.find(c => c.id === cur.selected_conjecture_id)

  return (
    <div>
      <div className="no-print">
        <PageTitle step="05 · My Research" title="탐구 기록" subtitle="저장한 탐구를 다시 열어 이어서 진행하거나, 보고서(Markdown·PDF)로 내보냅니다." />
      </div>
      <ErrorBox message={err} onClose={() => setErr(null)} />
      <div className="mt-4 grid gap-6 lg:grid-cols-[340px_1fr]">
        <div className="no-print space-y-3">
          <form onSubmit={e => { e.preventDefault(); refresh() }} className="flex gap-2">
            <input className={inputCls + ' font-sans'} value={q} onChange={e => setQ(e.target.value)} placeholder="제목·메모 검색" />
            <Button type="submit" variant="ghost" icon={<Search className="h-4 w-4" />} aria-label="검색" />
          </form>
          {list === null ? <p className="text-sm text-ink-3">불러오는 중…</p> : list.length === 0 ? (
            <p className="rounded-md border border-dashed border-rule p-4 text-sm text-ink-3">저장된 탐구가 없습니다.</p>
          ) : (
            <ul className="space-y-2">
              {list.map(r => (
                <li key={r.id}>
                  <button onClick={() => open(r.id)} className={`w-full rounded-md border p-3 text-left transition ${cur?.id === r.id ? 'border-ink bg-card shadow-[3px_3px_0_#1b1f2a]' : 'border-rule bg-card/70 hover:border-ink-3'}`}>
                    <div className="flex items-start justify-between gap-2"><span className="font-medium">{r.title}</span><StatusBadge status={r.status} /></div>
                    <div className="mt-1 text-[11px] text-ink-3">{KIND_KO[r.input_data?.kind ?? ''] ?? '자연어 주제'} · {fmtDate(r.updated_at)}</div>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="print-full">
          {!cur ? <div className="no-print"><Empty title="탐구를 선택하세요">왼쪽 목록에서 탐구를 고르면 상세 내용과 보고서 출력 메뉴가 나타납니다.</Empty></div> : (
            <div className="space-y-6">
              <Panel className="no-print" title="편집" kicker={`#${cur.id}`} actions={
                <div className="flex flex-wrap gap-2">
                  <Button variant="accent" icon={<FolderOpen className="h-4 w-4" />} onClick={continueWork}>불러와서 계속하기</Button>
                  <Button variant="ghost" loading={busy === 'md'} icon={<Download className="h-4 w-4" />} onClick={downloadMd}>Markdown</Button>
                  <Button variant="ghost" icon={<Printer className="h-4 w-4" />} onClick={() => window.print()}>PDF로 인쇄</Button>
                  <Button variant="danger" loading={busy === 'delete'} icon={<Trash2 className="h-4 w-4" />} onClick={remove}>삭제</Button>
                </div>
              }>
                <div className="grid gap-3">
                  <Field label="제목"><input className={inputCls + ' font-sans'} value={edit.title} onChange={e => setEdit({ ...edit, title: e.target.value })} /></Field>
                  <Field label="메모"><textarea className={inputCls + ' font-sans'} rows={3} value={edit.notes} onChange={e => setEdit({ ...edit, notes: e.target.value })} /></Field>
                  <div><Button loading={busy === 'save'} icon={<Save className="h-4 w-4" />} onClick={saveEdit}>변경 저장</Button></div>
                </div>
              </Panel>

              {/* 보고서 본문 (인쇄 대상) */}
              <article className="rounded-lg border border-rule bg-white p-6 md:p-8">
                <div className="flex items-start justify-between gap-4 border-b border-ink pb-4">
                  <div>
                    <div className="font-mono text-[11px] tracking-[0.25em] text-accent">CONJECTURE LAB · RESEARCH REPORT</div>
                    <h2 className="mt-1 font-display text-3xl font-semibold">{cur.title}</h2>
                    <div className="mt-1 text-xs text-ink-3">생성 {fmtDate(cur.created_at)} · 수정 {fmtDate(cur.updated_at)}</div>
                  </div>
                  <StatusBadge status={cur.status} size="lg" />
                </div>

                <h3 className="mt-6 flex items-center gap-2 font-display text-lg font-semibold"><FileText className="h-4 w-4 text-accent" />1. 입력 데이터</h3>
                <p className="mt-1 font-mono text-sm">
                  {KIND_KO[cur.input_data?.kind ?? ''] ?? '자연어 주제'}: {cur.input_data?.kind === 'range' ? `${cur.input_data.range_start} ~ ${cur.input_data.range_end}` : (cur.input_data?.text || cur.input_data?.topic)}
                  {cur.input_data?.kind === 'recurrence' && ` (초기항 ${cur.input_data.initial})`}
                </p>

                {cur.analysis && (
                  <>
                    <h3 className="mt-6 font-display text-lg font-semibold">2. 패턴 분석</h3>
                    {cur.analysis.terms.length > 0 && !cur.analysis.range_analysis && (
                      <p className="mt-1 font-mono text-xs text-ink-2">{cur.analysis.terms.slice(0, 20).map(t => t.value).join(', ')}{cur.analysis.terms.length > 20 ? ', …' : ''}</p>
                    )}
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{cur.analysis.summary.map(s => <li key={s}>{s}</li>)}</ul>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-ink-3">{cur.analysis.limitations.map(s => <li key={s}>{s}</li>)}</ul>
                  </>
                )}

                {cur.conjectures.length > 0 && (
                  <>
                    <h3 className="mt-6 font-display text-lg font-semibold">3. 생성된 추측</h3>
                    <ol className="mt-2 space-y-3">
                      {cur.conjectures.map((c, i) => (
                        <li key={c.id} className={`rounded-md border p-3 ${c.id === cur.selected_conjecture_id ? 'border-ink' : 'border-rule'}`}>
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-medium">{i + 1}. {c.title}{c.id === cur.selected_conjecture_id && <span className="ml-2 text-xs text-accent">★ 선택</span>}</span>
                            {c.precheck && <StatusBadge status={c.precheck.status} />}
                          </div>
                          {c.statement && <p className="mt-1 text-sm text-ink-2"><MathText text={c.statement} /></p>}
                          {c.latex && <MathRenderer latex={c.latex} display />}
                          <div className="text-[11px] text-ink-3">독창성: {c.novelty === 'known' ? `알려진 결과 (${c.known_as})` : '미확인'}</div>
                        </li>
                      ))}
                    </ol>
                  </>
                )}

                {cur.verification && (
                  <>
                    <h3 className="mt-6 font-display text-lg font-semibold">4. 검증 결과{sel ? ` — ${sel.title}` : ''}</h3>
                    <MathRenderer latex={cur.verification.statement_latex} display />
                    <p className="text-sm"><StatusBadge status={cur.verification.status} /> <span className="ml-2">{cur.verification.headline}</span></p>
                    <p className="mt-1 text-xs text-ink-3">검사 {cur.verification.checked}개 · n = {cur.verification.range.start} ~ {cur.verification.range.last_checked}</p>
                    {cur.verification.counterexamples.length > 0 && (
                      <p className="mt-1 font-mono text-xs text-refuted">반례: {cur.verification.counterexamples.slice(0, 8).map(c => `n=${c.n}`).join(', ')}</p>
                    )}
                    <ul className="mt-1 list-disc pl-5 text-xs text-ink-2">{cur.verification.notes.map(n => <li key={n}>{n}</li>)}</ul>
                    {cur.verification.proof && <div className="mt-3"><EngineProofView proof={cur.verification.proof} /></div>}
                  </>
                )}

                {cur.explanation && (
                  <>
                    <h3 className="mt-6 font-display text-lg font-semibold">5. 수학적 원리</h3>
                    <p className="mt-1 text-sm"><MathText text={cur.explanation.definition} /></p>
                    {cur.explanation.origin && <p className="mt-2 text-sm text-ink-2"><MathText text={cur.explanation.origin} /></p>}
                    {cur.explanation.engine_proof && !cur.verification?.proof && <div className="mt-3"><EngineProofView proof={cur.explanation.engine_proof} /></div>}
                    {cur.explanation.proof && cur.explanation.proof.steps.length > 0 && (
                      <div className="mt-3">
                        <div className="mb-2 text-sm font-medium">{cur.explanation.proof.status === 'ai_draft' ? '증명 초안 (AI 작성 · 검토 필요)' : cur.explanation.proof.method}</div>
                        <ProofSteps steps={cur.explanation.proof.steps} />
                      </div>
                    )}
                    {cur.explanation.extensions.length > 0 && (
                      <ul className="mt-3 list-disc pl-5 text-sm text-ink-2">{cur.explanation.extensions.map(x => <li key={x}><MathText text={x} /></li>)}</ul>
                    )}
                  </>
                )}

                {cur.notes && (<><h3 className="mt-6 font-display text-lg font-semibold">6. 메모</h3><p className="mt-1 whitespace-pre-wrap text-sm">{cur.notes}</p></>)}

                <p className="mt-8 border-t border-rule pt-3 text-[11px] text-ink-3">
                  SUPPORTED는 지정한 범위의 수치 실험 결과이며 증명이 아닙니다. PROVEN은 수학 엔진이 엄밀한 논증을 확인한 경우에만 표시됩니다. AI가 작성한 증명은 검토가 필요한 초안입니다.
                </p>
              </article>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
