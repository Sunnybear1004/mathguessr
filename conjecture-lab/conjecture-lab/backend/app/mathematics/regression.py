"""회귀 분석: (x, y) 쌍에 1~3차 다항식을 최소제곱법으로 맞추고
잔차(오차), R², 수정 R², AIC로 후보를 비교한다.

결과는 입력 데이터에 대한 '근사'이며 증명이 아니다.
"""
from __future__ import annotations

import math

import numpy as np
import sympy as sp
from scipy import stats

from app.mathematics.symbolic import MathInputError, to_latex

MAX_POINTS = 200
MAX_DEGREE = 3
_X = sp.Symbol("x")
_NAMES = {1: "1차 (직선)", 2: "2차 (포물선)", 3: "3차"}


def _r(v, nd: int = 6):
    return None if v is None else float(round(float(v), nd))


def parse_points(points):
    if not points or len(points) < 4:
        raise MathInputError("회귀 분석에는 최소 4개의 (x, y) 쌍이 필요합니다.")
    if len(points) > MAX_POINTS:
        raise MathInputError(f"점은 최대 {MAX_POINTS}개까지 입력할 수 있습니다.")
    xs, ys = [], []
    for p in points:
        if len(p) != 2:
            raise MathInputError("각 점은 x, y 두 값이어야 합니다.")
        x, y = float(p[0]), float(p[1])
        if not (math.isfinite(x) and math.isfinite(y)):
            raise MathInputError("유한한 실수만 입력할 수 있습니다.")
        xs.append(x)
        ys.append(y)
    if len(set(xs)) < 2:
        raise MathInputError("서로 다른 x 값이 최소 2개 필요합니다.")
    if len(set(ys)) < 2:
        raise MathInputError("y 값이 모두 같아 회귀 분석을 할 수 없습니다.")
    return np.array(xs), np.array(ys)


def _fit_degree(x: np.ndarray, y: np.ndarray, d: int) -> dict:
    n, k = len(x), d + 1
    coef = np.polyfit(x, y, d)  # 가장 높은 차수부터
    resid = y - np.polyval(coef, x)
    sse = float(np.sum(resid ** 2))
    sst = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - sse / sst
    dof = n - k
    adj = 1.0 - (1.0 - r2) * (n - 1) / dof
    # 완전 적합일 때 수치 잡음이 AIC를 흔들지 않도록 SSE의 하한을 둔다
    sse_eff = max(sse, 1e-12 * sst)
    aic = n * math.log(sse_eff / n) + 2 * k
    s = math.sqrt(sse / dof)

    # 예측구간 평균 반폭 (95%, 각 관측 x에서)
    M = np.vander(x, k)
    try:
        inv = np.linalg.inv(M.T @ M)
    except np.linalg.LinAlgError:
        inv = np.linalg.pinv(M.T @ M)
    h = np.einsum("ij,jk,ik->i", M, inv, M)
    half = stats.t.ppf(0.975, dof) * s * np.sqrt(1.0 + h)

    expr = sum(sp.Float(round(float(c), 4), 4) * _X ** (d - i) for i, c in enumerate(coef))
    return {
        "degree": d,
        "name": _NAMES[d],
        "coefficients": [_r(c) for c in coef],
        "expression": str(expr),
        "latex": to_latex(expr),
        "rmse": _r(math.sqrt(sse / n)),
        "mean_abs_error": _r(float(np.mean(np.abs(resid)))),
        "max_abs_error": _r(float(np.max(np.abs(resid)))),
        "residual_std": _r(s),
        "r2": _r(r2),
        "adj_r2": _r(adj),
        "aic": _r(aic, 4),
        "exact_fit": bool(sse <= 1e-12 * sst),
        "pi_half_width_mean": _r(float(np.mean(half))),
        "residuals": [_r(e) for e in resid],
    }


def analyze_points(points, max_degree: int = 3) -> dict:
    x, y = parse_points(points)
    max_degree = max(1, min(MAX_DEGREE, int(max_degree)))
    fits, skipped, notes = [], [], []
    for d in range(1, max_degree + 1):
        if len(x) < d + 3:
            skipped.append({
                "degree": d,
                "reason": f"점이 {len(x)}개뿐이라 {d}차 모델의 오차 자유도를 확보할 수 없습니다 (최소 {d + 3}개 필요).",
            })
            continue
        fits.append(_fit_degree(x, y, d))
    if not fits:
        raise MathInputError("점이 부족해 어떤 모델도 평가할 수 없습니다.")

    for f in fits:
        if f["exact_fit"]:
            notes.append(
                f"{f['degree']}차 모델이 모든 점을 거의 정확히 지납니다. 데이터가 정확한 다항식일 수도 있지만, "
                "측정 오차를 반영하지 못하는 과적합일 수도 있습니다."
            )
    notes.append("차수가 높을수록 R²는 항상 같거나 커집니다. 그래서 R²보다 수정 R²와 AIC를 함께 봅니다. AIC는 작을수록 좋습니다.")
    notes.append(f"예측구간은 데이터 범위 {x.min():g}~{x.max():g} 안에서 신뢰하기 좋습니다. 범위 밖 예측은 불확실성이 빠르게 커집니다.")

    by_adj = sorted(fits, key=lambda f: -f["adj_r2"])
    by_aic = sorted(fits, key=lambda f: f["aic"])
    for i, f in enumerate(by_adj, 1):
        f["rank_adj_r2"] = i
    for i, f in enumerate(by_aic, 1):
        f["rank_aic"] = i

    return {
        "n": int(len(x)),
        "x_range": [_r(x.min()), _r(x.max())],
        "fits": fits,
        "skipped": skipped,
        "best_by_adj_r2": by_adj[0]["degree"],
        "best_by_aic": by_aic[0]["degree"],
        "agreement": by_adj[0]["degree"] == by_aic[0]["degree"],
        "notes": notes,
    }
