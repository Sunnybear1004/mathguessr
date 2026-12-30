import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.mathematics.regression import analyze_points
from app.mathematics.symbolic import MathInputError

NOISY_LINE = [[1, 3.1], [2, 4.9], [3, 7.2], [4, 8.8], [5, 11.1], [6, 13.0], [7, 14.9], [8, 17.2]]


def test_exact_quadratic_is_recovered_and_preferred():
    pts = [[x, 2 * x * x - 3 * x + 1] for x in range(1, 9)]
    r = analyze_points(pts, 3)
    f2 = next(f for f in r["fits"] if f["degree"] == 2)
    assert f2["exact_fit"]
    assert f2["r2"] == pytest.approx(1.0)
    assert f2["coefficients"] == pytest.approx([2, -3, 1], abs=1e-4)
    assert r["best_by_aic"] == 2
    assert r["best_by_adj_r2"] == 2


def test_noisy_line_prefers_linear_by_aic():
    r = analyze_points(NOISY_LINE, 3)
    assert r["best_by_aic"] == 1
    f1 = next(f for f in r["fits"] if f["degree"] == 1)
    assert f1["adj_r2"] > 0.99
    assert f1["max_abs_error"] < 0.5
    assert f1["pi_half_width_mean"] > 0


def test_r2_never_decreases_with_degree():
    r = analyze_points(NOISY_LINE, 3)
    r2s = [f["r2"] for f in r["fits"]]
    assert r2s == sorted(r2s)


def test_small_sample_skips_high_degree():
    r = analyze_points([[1, 1], [2, 4], [3, 9], [4, 15], [5, 26]], 3)
    assert [f["degree"] for f in r["fits"]] == [1, 2]
    assert [s["degree"] for s in r["skipped"]] == [3]


@pytest.mark.parametrize(
    "pts",
    [
        [[1, 1], [2, 2], [3, 3]],           # 점 부족
        [[1, 1], [1, 2], [1, 3], [1, 4]],   # x 값이 모두 같음
        [[1, 5], [2, 5], [3, 5], [4, 5]],   # y 값이 모두 같음
        [[1, 1, 1]] * 4,                    # 차원 오류
    ],
)
def test_bad_input_rejected(pts):
    with pytest.raises(MathInputError):
        analyze_points(pts, 3)


def test_api_regression_offline():
    with TestClient(app) as c:
        res = c.post("/api/pattern/regression", json={"points": NOISY_LINE, "max_degree": 3, "guidance": ""})
        assert res.status_code == 200
        body = res.json()
        assert body["interpretation"]["mode"] == "offline"
        assert body["interpretation"]["caveats"]
        assert len(body["fits"]) == 3
        bad = c.post("/api/pattern/regression", json={"points": [[1, 1], [2, 2]]})
        assert bad.status_code == 422
