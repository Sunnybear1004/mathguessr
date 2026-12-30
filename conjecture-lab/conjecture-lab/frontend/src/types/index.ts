export type InputKind = 'terms' | 'formula' | 'recurrence' | 'range'
export type Status = 'PROVEN' | 'SUPPORTED' | 'REFUTED' | 'UNVERIFIED'

export interface SequenceInput {
  kind: InputKind
  text: string
  start: number
  count: number
  initial: string
  range_start: number
  range_end: number
}

export interface PatternOptions {
  differences: boolean
  interpolation: boolean
  recurrence: boolean
  number_theory: boolean
}

export interface Term { n: number; value: string; float: number | null }

export interface Recurrence {
  type: 'linear' | 'multiplicative'
  kind: string
  order: number
  expression: string
  check_expression: string
  latex: string
  valid_from: number
  fitted_terms: number
  verified_terms: number
  note: string
}

export interface ModPattern {
  modulus: number
  residues: number[]
  distinct_residues: number[]
  period: number | null
  constant: boolean
  missing_residues: number[]
}

export interface PatternAnalysis {
  source: { kind: InputKind; start: number; label: string; computable_beyond_input: boolean; rule_latex?: string }
  terms: Term[]
  count: number
  all_integer: boolean
  summary: string[]
  limitations: string[]
  finite_differences?: {
    table: string[][]
    constant_level: number | null
    degree_candidate: number | null
    confidence: 'high' | 'low' | 'none'
    note: string
  }
  polynomial?: {
    found: boolean
    expression: string
    latex: string
    factored_latex?: string | null
    degree: number
    points_used: number
    verified_on_extra: number
    methods_agree?: boolean
    method: string
    newton?: { coefficients: string[]; latex: string }
    unique_note: string
  }
  partial_sum?: { expression: string; latex: string; summand: string; note: string }
  recurrences?: Recurrence[]
  ratios?: string[]
  growth?: { exponential_ratio: number; exponential_r2: number; power_exponent?: number; power_r2?: number; best: string; note: string }
  number_theory?: {
    prime_terms: { n: number; value: string }[]
    prime_count: number
    all_prime: boolean
    gcd_all: number
    consecutive_coprime: boolean
    perfect_square_indices: number[]
    all_squares: boolean
    parity: string[]
    mod_patterns: ModPattern[]
    factorizations: { n: number; value: string; latex?: string; divisor_count?: number | null }[]
    partial_sums: string[]
  }
  range_analysis?: {
    range: [number, number]
    prime_count: number
    primes: number[]
    primes_truncated: boolean
    gaps: number[]
    gap_histogram: Record<string, number>
    max_gap: number | null
    max_gap_between: [number, number] | null
    twin_prime_pairs: [number, number][]
    twin_prime_count: number
    prime_mod4: Record<string, number>
    prime_mod6: Record<string, number>
    density_buckets: { from: number; to: number; primes: number }[]
    pnt_estimate: number | null
    pnt_note: string | null
  }
}

export interface Precheck {
  status: Status
  headline: string
  range?: { start: number; end: number; last_checked: number | null }
  counterexamples?: Counterexample[]
  statement_latex?: string
  error?: boolean
}

export interface Conjecture {
  id: string
  title: string
  statement: string
  latex: string
  check: { expression: string; start: number }
  rationale: string
  conditions: string
  concepts: string[]
  verification_method: string
  follow_up_questions: string[]
  novelty: 'known' | 'unverified'
  known_as: string
  source: 'ai' | 'engine-rules' | 'user'
  precheck?: Precheck
  edited?: boolean
}

export interface GenerateResult { mode: 'ai' | 'offline'; conjectures: Conjecture[]; warnings: string[] }

export interface Counterexample { n: number; lhs: string; rhs: string | null }

export interface ProofStep { label?: string; latex?: string; justification?: string; uncertain?: boolean }

export interface EngineProof {
  method: string
  steps: ProofStep[]
  note?: string
  conclusion?: string
  engine_checked?: boolean
  alternative?: EngineProof
}

export interface VerificationResult {
  statement: string
  statement_latex: string
  status: Status
  headline: string
  range: { start: number; end: number; last_checked: number | null }
  checked: number
  passed: number
  counterexamples: Counterexample[]
  undefined: { n: number; reason: string }[]
  series: { n: number; lhs: number | null; rhs: number | null; ok: boolean }[]
  relation: string | null
  proof: EngineProof | null
  notes: string[]
  elapsed_seconds: number
}

export interface Explanation {
  mode: 'ai' | 'offline'
  conjecture_id: string
  statement_latex: string
  engine_status?: Status
  engine_proof: EngineProof | null
  definition: string
  definition_latex?: string
  origin: string
  concepts: { name: string; description: string }[]
  derivation: { title: string; latex: string; explanation: string }[]
  proof: { status: 'ai_draft' | 'refuted' | 'not_available'; method: string; steps: ProofStep[]; conclusion?: string } | null
  alternative_proofs: { method: string; outline: string }[]
  related_properties: { name: string; description: string }[]
  extensions: string[]
  warnings: string[]
}

export interface ResearchRecord {
  id: number
  title: string
  input_data: Partial<SequenceInput> & { topic?: string }
  analysis: PatternAnalysis | null
  conjectures: Conjecture[]
  selected_conjecture_id: string | null
  verification: VerificationResult | null
  explanation: Explanation | null
  notes: string
  status: Status
  created_at: string
  updated_at: string
}

export type ResearchSummary = Pick<ResearchRecord, 'id' | 'title' | 'status' | 'input_data' | 'created_at' | 'updated_at'>

export interface Health {
  status: string
  ai_enabled: boolean
  ai_provider: string | null
  ai_model: string | null
  limits: { max_terms: number; max_range: number; max_verify_span: number; verify_time_budget: number }
}

export interface RegressionFit {
  degree: number
  name: string
  coefficients: number[]
  expression: string
  latex: string
  rmse: number
  mean_abs_error: number
  max_abs_error: number
  residual_std: number
  r2: number
  adj_r2: number
  aic: number
  exact_fit: boolean
  pi_half_width_mean: number
  residuals: number[]
  rank_adj_r2: number
  rank_aic: number
}

export interface RegressionResult {
  n: number
  x_range: [number, number]
  fits: RegressionFit[]
  skipped: { degree: number; reason: string }[]
  best_by_adj_r2: number
  best_by_aic: number
  agreement: boolean
  notes: string[]
  interpretation: {
    mode: 'ai' | 'offline'
    summary: string
    error_analysis: string
    candidates: { degree: number; comment: string }[]
    recommendation: string
    caveats?: string[]
    warnings: string[]
  }
}
