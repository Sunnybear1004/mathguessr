"""회귀 결과 해석기. AI는 엔진이 계산한 오차 수치를 읽고 해석만 한다. 수치를 새로 만들지 않는다."""
from __future__ import annotations

import json

from app.ai.client import AIResponseError, AIUnavailable, complete_json
from app.core.config import settings

SYSTEM = """당신은 데이터 분석을 돕는 수학 교사입니다. 입력은 수학 엔진이 계산한 회귀 분석 결과(JSON)입니다.

규칙:
1. 수치(rmse, r2, adj_r2, aic, pi_half_width_mean 등)는 입력에 있는 값만 인용하세요. 새로 계산하거나 지어내지 마세요.
2. 오차 범위는 평균 절대 오차, 최대 오차, 예측구간 반폭을 근거로 설명하세요.
3. 후보 함수는 '추천'이 아니라 '후보'로 제시하세요. 수정 R²와 AIC가 다른 차수를 가리키면 그 차이를 설명하세요.
4. 결과는 근사이며 증명이 아니라는 점을 caveats에 반드시 포함하세요.
5. 과적합 가능성(exact_fit, 점의 개수)을 고려해 주의사항을 쓰세요.
6. 한국어, 고등학교 수학 수준으로 쓰세요.

출력은 JSON 하나만 쓰세요:
{"summary": "전체 요약 2~3문장",
 "error_analysis": "잔차와 예측구간으로 본 오차 범위 설명",
 "candidates": [{"degree": 2, "comment": "이 후보의 장단점"}],
 "recommendation": "어떤 후보를 먼저 검토하면 좋은지와 이유",
 "caveats": ["주의사항"]}"""

_FIT_KEYS = (
    "degree", "expression", "rmse", "mean_abs_error", "max_abs_error", "r2", "adj_r2", "aic",
    "pi_half_width_mean", "exact_fit", "rank_adj_r2", "rank_aic",
)


def _compact(result: dict, guidance: str) -> dict:
    return {
        "n": result["n"],
        "x_range": result["x_range"],
        "fits": [{k: f[k] for k in _FIT_KEYS} for f in result["fits"]],
        "skipped": result["skipped"],
        "best_by_adj_r2": result["best_by_adj_r2"],
        "best_by_aic": result["best_by_aic"],
        "agreement": result["agreement"],
        "notes": result["notes"],
        "user_guidance": guidance,
    }


def _offline(result: dict) -> dict:
    fits = {f["degree"]: f for f in result["fits"]}
    best = fits[result["best_by_adj_r2"]]
    summary = (
        f"{result['n']}개의 점에 대해 {len(result['fits'])}개 모델을 비교했습니다. "
        f"수정 R² 기준 후보는 {result['best_by_adj_r2']}차, AIC 기준 후보는 {result['best_by_aic']}차입니다."
    )
    error = (
        f"{best['degree']}차 모델의 평균 절대 오차는 {best['mean_abs_error']}, 최대 오차는 {best['max_abs_error']}입니다. "
        f"95% 예측구간의 평균 반폭은 약 {best['pi_half_width_mean']}입니다."
    )
    candidates = [
        {
            "degree": f["degree"],
            "comment": (
                f"R² {f['r2']}, 수정 R² {f['adj_r2']}, AIC {f['aic']} "
                f"(수정 R² 순위 {f['rank_adj_r2']}, AIC 순위 {f['rank_aic']})"
            ),
        }
        for f in result["fits"]
    ]
    recommendation = (
        "두 기준이 같은 차수를 가리킵니다. 이 차수를 먼저 검토하세요."
        if result["agreement"]
        else "두 기준이 다른 차수를 가리킵니다. AIC가 작은 쪽은 단순하면서도 잘 맞는 모델이므로 함께 검토하세요."
    )
    return {
        "summary": summary,
        "error_analysis": error,
        "candidates": candidates,
        "recommendation": recommendation,
        "caveats": result["notes"] + ["이 결과는 입력 데이터에 대한 근사이며 증명이 아닙니다."],
    }


def interpret(result: dict, guidance: str = "") -> dict:
    if not settings.ai_enabled:
        return {"mode": "offline", "warnings": ["AI 키가 없어 규칙 기반 해석을 표시합니다."], **_offline(result)}
    try:
        body = complete_json(
            SYSTEM,
            "다음은 회귀 분석 결과입니다. 이를 해석하세요.\n" + json.dumps(_compact(result, guidance), ensure_ascii=False),
        )
        if not isinstance(body, dict):
            raise AIResponseError("AI 응답 형식 오류")
        return {"mode": "ai", "warnings": [], **body}
    except (AIUnavailable, AIResponseError) as exc:
        return {"mode": "offline", "warnings": [f"{exc} 규칙 기반 해석으로 대신합니다."], **_offline(result)}
