# CONJECTURE LAB

**Discover. Conjecture. Verify. Understand.**

AI와 수학 엔진으로 수의 패턴을 발견하고, 추측을 세우고, 검증하고, 원리를 탐구하는 웹 기반 수학 연구 플랫폼입니다.

```
수학적 데이터 입력 → 패턴 발견 → 추측 생성 → 수학적 검증 → 반례 탐색 → 원리 분석 → 증명 → 새로운 추측으로 확장
```

## 빠른 시작

필요한 것: Python 3.11 이상, Node.js 20 이상

```bash
# 1) 백엔드
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env                              # (선택) LLM_API_KEY 입력
uvicorn app.main:app --reload --port 8000

# 2) 프론트엔드 (새 터미널)
cd frontend
npm install
npm run dev                                             # http://localhost:5173
```

API 문서는 http://localhost:8000/docs 에서 볼 수 있습니다.

**API 키가 없어도 전부 동작합니다.** 키가 없으면 "오프라인 모드"가 되어, 엔진 분석 결과에서 규칙 기반으로 추측을 만들고 템플릿으로 원리를 설명합니다. `.env`에 `LLM_API_KEY`를 넣으면 AI가 추측 생성과 원리 분석을 맡습니다. 자연어 탐구 주제는 AI가 있어야 쓸 수 있습니다.

## 설계 원칙과 구현 방식

| 원칙 | 구현 |
|---|---|
| AI와 수학 엔진 분리 | `mathematics/`, `verification/`은 AI를 전혀 모름. AI(`ai/`)는 엔진 결과만 입력으로 받음 |
| 실제 계산은 Python 엔진 | SymPy 정확 산술(정수·유리수). 부동소수 비교 없음 |
| AI 추측을 참으로 간주하지 않음 | 생성 직후 엔진이 각 추측의 `check.expression`을 다시 계산해 예비 검증. AI가 쓴 상태 값은 버림 |
| 실험과 증명 구분 | 아래 상태 판정 규칙 참고 |
| 사용자가 수정·재검증 | 추측 카드 "직접 수정", 검증 화면에서 명제 편집, "직접 추측 세우기" |
| 안전한 수식 파싱 | 문자 화이트리스트 → 식별자 화이트리스트 → 내장 함수가 없는 네임스페이스에서 SymPy 파싱. `eval` 없음 |
| 계산 폭주 방지 | 모든 계산을 별도 프로세스에서 실행하고 시간 제한을 넘기면 종료 (`core/sandbox.py`) |
| API 키 비노출 | 키는 백엔드 환경 변수에만 있음. `/api/health`도 키를 반환하지 않음 |

### 검증 상태 판정 규칙

- **REFUTED**: 정확한 계산으로 반례를 하나 이상 찾음
- **PROVEN**: 엔진이 다음 중 하나를 확인한 경우에만 표시
  1. 기호 항등식: 양변을 n에 대한 식으로 계산한 차가 정확히 0 (CAS)
  2. 정수계수 다항식에 대한 모듈러 명제: 완전 잉여계(n mod m의 모든 경우) 검사
  3. 점화식 수열의 닫힌 형태: 초기항 일치 + 점화식 대입 항등식 (귀납법)
- **SUPPORTED**: 지정한 범위의 모든 값에서 성립했지만 증명은 없음
- **UNVERIFIED**: 검사할 수 있는 값이 없었음

AI가 쓴 증명은 내용과 관계없이 항상 "AI 작성 초안 — 검토 필요"로 표시하며 PROVEN 근거로 쓰지 않습니다. 항 목록으로만 주어진 수열은 입력 범위 밖을 알 수 없으므로 절대 PROVEN이 되지 않습니다.

## 검증식 문법

| 항목 | 예 |
|---|---|
| 변수 | `n` (자유 변수), 합·곱 색인 `k`, `i`, `j` |
| 입력 수열의 항 | `a(n)`, `a(n-1)`, `a(k)` |
| 합 / 곱 | `sum(2k-1, k, 1, n)`, `prod(k, k, 1, n)` |
| 정수론 | `Mod(x, m)`, `gcd`, `lcm`, `isprime(x)`, `divides(d, x)`, `prime(n)`, `nextprime(n)`, `primepi(x)`, `phi`, `tau`, `sigma` |
| 기타 | `sqrt`, `n!`, `factorial`, `binomial`, `fib`, `floor`, `ceiling`, `abs`, `min`, `max`, `log`, `exp` |
| 관계 | `==  !=  <  <=  >  >=` (없으면 0이 아닌지 검사하는 술어) |

```
sum(k^3, k, 1, n) == sum(k, k, 1, n)^2     → PROVEN (CAS)
Mod(n^3 - n, 6) == 0                        → PROVEN (완전 잉여계)
isprime(n^2 + n + 41)                       → REFUTED (n = 40)
nextprime(n) < 2n                           → SUPPORTED (베르트랑 공준: 범위 안에서만 확인)
```

## API

| Method | Endpoint | 기능 |
|---|---|---|
| POST | `/api/pattern/analyze` | 패턴 분석 |
| GET | `/api/pattern/syntax` | 수식 문법 도움말 |
| POST | `/api/conjecture/generate` | 추측 생성 (+ 엔진 예비 검증) |
| POST | `/api/conjecture/validate` | 수정한 검증식 문법 확인 |
| POST | `/api/conjecture/verify` | 추측 검증·반례 탐색·증명 판정 |
| POST | `/api/math/explain` | 수학적 원리 설명 |
| POST | `/api/research` | 탐구 기록 저장 |
| GET | `/api/research?q=` | 탐구 기록 목록·검색 |
| GET | `/api/research/{id}` | 특정 탐구 조회 |
| PUT | `/api/research/{id}` | 탐구 수정 |
| DELETE | `/api/research/{id}` | 탐구 삭제 |
| GET | `/api/research/{id}/report` | Markdown 보고서 |
| GET | `/api/health` | 서버·AI 연결 상태 |

PDF는 My Research 화면의 "PDF로 인쇄"(브라우저 인쇄 → PDF로 저장)로 만듭니다.

## 테스트

```bash
cd backend && pytest -q          # 48개: 파서 안전성, 분석, 상태 판정, API 흐름, AI 응답 계약, 계산 시간 제한
cd frontend && npm run build     # 타입 검사 + 빌드
```

## 기획서 대비 추가된 파일

- `backend/app/mathematics/analyzer.py`: 분석 모듈 총괄
- `backend/app/core/sandbox.py`, `core/jobs.py`: 시간 제한이 있는 계산 프로세스
- `frontend/src/state/LabContext.tsx`: 화면 사이 탐구 상태 공유 (브라우저에 임시 보관)
- `frontend/src/components/lab/AnalysisPanels.tsx`, `charts/Plot.tsx`, `charts/VerificationChart.tsx`, `conjecture/ProofView.tsx`, `common/ui.tsx`

## 확장 계획

- Z3로 부등식·제약 조건 검증, Lean 4로 형식 증명 내보내기
- PostgreSQL: `DATABASE_URL`만 바꾸면 됨 (SQLAlchemy)
- 사용자 계정, OEIS 대조로 알려진 수열인지 확인
