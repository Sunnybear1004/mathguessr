"""유한차분법: 차분표를 만들고 일정해지는 단계로 다항식 차수 후보를 찾는다."""
from __future__ import annotations

import sympy as sp

from app.mathematics.symbolic import fmt


def difference_table(values: list[sp.Rational], max_levels: int = 12) -> list[list[sp.Rational]]:
    table = [list(values)]
    while len(table[-1]) > 1 and len(table) <= max_levels:
        row = table[-1]
        table.append([row[t + 1] - row[t] for t in range(len(row) - 1)])
    return table


def analyze_differences(values: list[sp.Rational]) -> dict:
    table = difference_table(values)
    constant_level = None
    for lvl, row in enumerate(table):
        if len(row) >= 2 and all(v == row[0] for v in row):
            constant_level = lvl
            break

    degree = None
    confidence = "none"
    note: str
    if constant_level is not None:
        row = table[constant_level]
        if all(v == 0 for v in row):
            degree = max(constant_level - 1, 0) if constant_level > 0 else None
            if constant_level == 0:
                degree = 0  # 영수열
        else:
            degree = constant_level
        # 일정한 행에 남은 항이 많을수록 신뢰도가 높다
        if len(row) >= 3:
            confidence = "high"
        elif len(row) == 2:
            confidence = "low"
        note = (
            f"{constant_level}차 차분이 {fmt(row[0])}(으)로 일정합니다 "
            f"(일정한 값 {len(row)}개 확인). 주어진 항은 {degree}차 다항식으로 설명될 수 있습니다."
        )
        if confidence == "low":
            note += " 다만 일정한 값이 2개뿐이라 근거가 약합니다. 항을 더 입력하면 신뢰도가 올라갑니다."
    else:
        note = (
            "어떤 단계의 차분도 일정하지 않습니다. 주어진 범위에서는 다항식 수열이 아닐 가능성이 큽니다 "
            "(지수적 증가, 점화식, 비다항 규칙 등을 의심해 볼 수 있습니다)."
        )

    return {
        "table": [[fmt(v) for v in row] for row in table],
        "constant_level": constant_level,
        "degree_candidate": degree,
        "confidence": confidence,
        "note": note,
    }
