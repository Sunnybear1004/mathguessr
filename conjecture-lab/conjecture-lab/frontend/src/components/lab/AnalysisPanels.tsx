import type { PatternAnalysis } from '../../types'
import { BarChart } from '../charts/VerificationChart'
import { sup } from '../charts/DifferenceChart'
import { MathRenderer } from '../common/MathRenderer'
import { Chip, Panel } from '../common/ui'

/** 삼각형 모양 차분표: 각 단계의 값이 위 두 값 사이에 놓인다. */
export function DifferenceTable({ analysis }: { analysis: PatternAnalysis }) {
  const fd = analysis.finite_differences
  if (!fd) return null
  const rows = fd.table.slice(0, Math.min(fd.table.length, (fd.constant_level ?? 6) + 2))
  const cols = Math.min(rows[0].length, 16)
  return (
    <div className="overflow-x-auto">
      <table className="border-separate border-spacing-0 font-mono text-[13px] num">
        <tbody>
          <tr>
            <th className="sticky left-0 bg-card pr-3 text-left text-[11px] font-normal text-ink-3">n</th>
            {analysis.terms.slice(0, cols).map(t => (
              <td key={t.n} colSpan={2} className="px-1 text-center text-[11px] text-ink-3">{t.n}</td>
            ))}
          </tr>
          {rows.map((row, lvl) => {
            const isConst = lvl === fd.constant_level
            return (
              <tr key={lvl}>
                <th className={`sticky left-0 bg-card pr-3 text-left text-[11px] font-normal ${isConst ? 'text-accent' : 'text-ink-3'}`}>
                  {lvl === 0 ? 'a(n)' : `Δ${sup(lvl)}`}
                </th>
                {lvl > 0 && Array.from({ length: lvl }).map((_, k) => <td key={'pad' + k} className="w-6" />)}
                {row.slice(0, cols - lvl).map((v, i) => (
                  <td key={i} colSpan={2} className="px-1 py-1 text-center">
                    <span className={`inline-block min-w-9 rounded px-1.5 py-0.5 ${isConst ? 'bg-accent-soft font-semibold text-accent' : lvl === 0 ? 'bg-paper-2 font-semibold' : ''}`}>{v}</span>
                  </td>
                ))}
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className={`mt-3 text-sm ${fd.constant_level !== null ? 'text-ink' : 'text-ink-2'}`}>{fd.note}</p>
    </div>
  )
}

export function GeneralTermPanel({ analysis }: { analysis: PatternAnalysis }) {
  const p = analysis.polynomial
  if (!p) return null
  return (
    <Panel title="일반항 후보" kicker="Interpolation">
      {p.found ? (
        <div className="space-y-3">
          <div className="rounded-md bg-paper px-4 py-3"><MathRenderer display latex={`a_n = ${p.latex}`} /></div>
          {p.factored_latex && <div className="text-sm text-ink-2">인수분해: <MathRenderer latex={`a_n = ${p.factored_latex}`} /></div>}
          {p.newton && (
            <div className="text-sm text-ink-2">
              <div className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-ink-3">Newton 전진차분 형태</div>
              <MathRenderer latex={p.newton.latex} />
            </div>
          )}
          <div className="flex flex-wrap gap-1.5">
            <Chip>{p.method}</Chip>
            <Chip>{p.points_used}개 점으로 결정</Chip>
            <Chip>추가 {p.verified_on_extra}개 항에서 일치</Chip>
            {p.methods_agree && <Chip>Lagrange = Newton ✓</Chip>}
          </div>
          <p className="text-sm text-ink-2">{p.unique_note}</p>
          {analysis.partial_sum && (
            <div className="border-t border-rule pt-3 text-sm">
              <div className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-ink-3">부분합 (CAS 계산)</div>
              <MathRenderer latex={`S_n = \\sum_{k=${analysis.source.start}}^{n} a_k = ${analysis.partial_sum.latex}`} />
              <p className="mt-1 text-xs text-ink-3">{analysis.partial_sum.note}</p>
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-2 text-sm text-ink-2">
          <p>남는 항으로 확인된 다항식 일반항이 없습니다.</p>
          <p className="text-xs text-ink-3">{p.unique_note}</p>
        </div>
      )}
    </Panel>
  )
}

export function RecurrencePanel({ analysis }: { analysis: PatternAnalysis }) {
  const recs = analysis.recurrences
  if (!recs) return null
  return (
    <Panel title="점화식 후보" kicker="Recurrence">
      {recs.length === 0 ? <p className="text-sm text-ink-2">간단한 점화식을 찾지 못했습니다.</p> : (
        <ul className="space-y-3">
          {recs.map(r => (
            <li key={r.expression} className="rounded-md border border-rule p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-medium">{r.kind}</span>
                <span className="font-mono text-[11px] text-ink-3">n ≥ {r.valid_from}</span>
              </div>
              <div className="mt-1"><MathRenderer latex={r.latex} display /></div>
              <p className="text-xs text-ink-2">{r.note}</p>
            </li>
          ))}
        </ul>
      )}
      {analysis.growth && (
        <div className="mt-4 border-t border-rule pt-3 text-xs text-ink-2">
          <span className="font-semibold text-ink">증가 속도 (수치 근사)</span> · 지수형 비율 ≈ <span className="font-mono">{analysis.growth.exponential_ratio}</span> (R² {analysis.growth.exponential_r2})
          {analysis.growth.power_exponent !== undefined && <> · 거듭제곱형 지수 ≈ <span className="font-mono">{analysis.growth.power_exponent}</span> (R² {analysis.growth.power_r2})</>}
          <div className="mt-1 text-ink-3">{analysis.growth.note}</div>
        </div>
      )}
    </Panel>
  )
}

const RES_COLORS = ['#1b1f2a', '#d6452b', '#1f5f99', '#1f7a4d', '#a06a12', '#6b4fa0', '#2b8a8a', '#b0537c', '#5c6b2e', '#7a7a7a', '#c48a2c', '#3d5a80']

export function NumberTheoryPanel({ analysis }: { analysis: PatternAnalysis }) {
  const nt = analysis.number_theory
  if (!nt) return null
  const stats = [
    { k: '소수인 항', v: `${nt.prime_count}개` },
    { k: '모든 항의 최대공약수', v: String(nt.gcd_all) },
    { k: '이웃 항 서로소', v: nt.consecutive_coprime ? '항상' : '아님' },
    { k: '완전제곱수인 항', v: `${nt.perfect_square_indices.length}개` },
  ]
  return (
    <Panel title="정수론 분석" kicker="Number theory">
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {stats.map(s => (
          <div key={s.k} className="rounded-md bg-paper px-3 py-2">
            <div className="text-[11px] text-ink-3">{s.k}</div>
            <div className="font-mono text-lg font-semibold">{s.v}</div>
          </div>
        ))}
      </div>
      {nt.prime_terms.length > 0 && (
        <p className="mt-3 text-xs text-ink-2">소수인 항: {nt.prime_terms.slice(0, 20).map(p => `a(${p.n})=${p.value}`).join(', ')}{nt.prime_terms.length > 20 ? ' …' : ''}</p>
      )}
      <div className="mt-5">
        <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-ink-3">나머지 패턴 (a(n) mod m)</div>
        <div className="overflow-x-auto">
          <table className="font-mono text-[11px] num">
            <tbody>
              {nt.mod_patterns.map(mp => (
                <tr key={mp.modulus}>
                  <th className="pr-2 text-right font-normal text-ink-3">mod {mp.modulus}</th>
                  {mp.residues.slice(0, 24).map((r, i) => (
                    <td key={i} className="p-[1px]">
                      <span className="grid h-6 w-6 place-items-center rounded-sm text-white" style={{ background: RES_COLORS[r % RES_COLORS.length], opacity: 0.35 + 0.65 * (r / Math.max(1, mp.modulus - 1)) }}>{r}</span>
                    </td>
                  ))}
                  <td className="whitespace-nowrap pl-2 text-ink-2">
                    {mp.constant ? `항상 ${mp.distinct_residues[0]}` : mp.period ? `주기 ${mp.period}` : ''}
                    {!mp.constant && mp.period && mp.missing_residues.length > 0 && mp.missing_residues.length < mp.modulus - 1 ? ` · 안 나오는 나머지 {${mp.missing_residues.join(',')}}` : ''}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <div className="mt-5">
        <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-ink-3">소인수분해</div>
        <div className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
          {nt.factorizations.map(f => (
            <div key={f.n} className="flex items-baseline gap-2">
              <span className="w-12 font-mono text-[11px] text-ink-3">a({f.n})</span>
              <span className="font-mono">{f.value}</span>
              <span className="text-ink-3">=</span>
              {f.latex ? <MathRenderer latex={f.latex} /> : <span className="text-xs text-ink-3">생략</span>}
              {f.divisor_count ? <span className="ml-auto text-[11px] text-ink-3">약수 {f.divisor_count}개</span> : null}
            </div>
          ))}
        </div>
      </div>
    </Panel>
  )
}

export function RangePanel({ analysis }: { analysis: PatternAnalysis }) {
  const r = analysis.range_analysis
  if (!r) return null
  const hist = Object.entries(r.gap_histogram)
  return (
    <div className="grid gap-6 xl:grid-cols-2">
      <Panel title={`${r.range[0]} ~ ${r.range[1]}의 소수`} kicker="Primes">
        <div className="grid grid-cols-3 gap-2">
          {[
            ['소수 개수', r.prime_count],
            ['쌍둥이 소수 쌍', r.twin_prime_count],
            ['최대 간격', r.max_gap ?? '—'],
          ].map(([k, v]) => (
            <div key={String(k)} className="rounded-md bg-paper px-3 py-2"><div className="text-[11px] text-ink-3">{k}</div><div className="font-mono text-xl font-semibold">{v}</div></div>
          ))}
        </div>
        {r.max_gap_between && <p className="mt-2 text-xs text-ink-2">최대 간격은 {r.max_gap_between[0]}과 {r.max_gap_between[1]} 사이입니다.</p>}
        {r.pnt_estimate !== null && <p className="mt-1 text-xs text-ink-3">x / ln x 근사: 약 {r.pnt_estimate} · {r.pnt_note}</p>}
        <div className="mt-4 text-[11px] font-semibold uppercase tracking-wider text-ink-3">소수를 나눈 나머지</div>
        <div className="mt-1 flex flex-wrap gap-2 text-xs">
          {Object.entries(r.prime_mod4).filter(([, v]) => v > 0).map(([k, v]) => <Chip key={'4' + k}>mod 4 = {k}: {v}개</Chip>)}
          {Object.entries(r.prime_mod6).filter(([, v]) => v > 0).map(([k, v]) => <Chip key={'6' + k}>mod 6 = {k}: {v}개</Chip>)}
        </div>
        <p className="mt-4 max-h-32 overflow-y-auto font-mono text-[11px] leading-relaxed text-ink-2">
          {r.primes.join(', ')}{r.primes_truncated ? ' …' : ''}
        </p>
      </Panel>
      <Panel title="소수 간격 분포" kicker="Gaps">
        <BarChart labels={hist.map(([g]) => g)} values={hist.map(([, c]) => c)} xTitle="이웃한 소수의 간격" yTitle="횟수" />
        <div className="mt-2">
          <BarChart labels={r.density_buckets.map(b => `${b.from}`)} values={r.density_buckets.map(b => b.primes)} xTitle="구간 시작값" yTitle="소수 개수" />
        </div>
      </Panel>
    </div>
  )
}
