"""계산 작업을 별도 프로세스에서 실행하고 시간 제한을 넘기면 강제 종료한다.

`factorial(10^9)`, `2^(2^n)` 처럼 한 번의 계산이 끝나지 않는 입력으로부터 서버를 보호한다.
작업은 app.core.jobs 의 함수 이름으로만 지정되며, 인자는 JSON 형태의 값만 전달한다.
"""
from __future__ import annotations

import multiprocessing as mp
import os
import queue
import traceback

from app.mathematics.symbolic import MathInputError, OutOfDataError

_ENABLED = os.getenv("SANDBOX", "1") != "0"


_CTX = None


def _ctx():
    """forkserver(리눅스/맥): 스레드가 있는 서버에서도 안전하고, 미리 불러온 SymPy 를 재사용해 빠르다.
    spawn(윈도우): 매번 새 파이썬을 띄우므로 조금 느리다."""
    global _CTX
    if _CTX is None:
        if "forkserver" in mp.get_all_start_methods():
            _CTX = mp.get_context("forkserver")
            _CTX.set_forkserver_preload(["app.core.jobs"])
        else:
            _CTX = mp.get_context("spawn")
    return _CTX


def _worker(job: str, kwargs: dict, q) -> None:
    try:
        from app.core import jobs

        q.put({"ok": True, "value": getattr(jobs, job)(**kwargs)})
    except (MathInputError, OutOfDataError) as exc:
        q.put({"ok": False, "kind": "input", "msg": str(exc)})
    except RecursionError:
        q.put({"ok": False, "kind": "input", "msg": "식이 너무 복잡합니다."})
    except Exception as exc:  # 예상하지 못한 오류도 사용자에게 투명하게
        q.put({"ok": False, "kind": "internal", "msg": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc(limit=3)})


class ComputationError(RuntimeError):
    pass


def run_limited(job: str, timeout: float, **kwargs):
    if not _ENABLED:
        from app.core import jobs

        return getattr(jobs, job)(**kwargs)
    ctx = _ctx()
    q = ctx.Queue()
    p = ctx.Process(target=_worker, args=(job, kwargs, q), daemon=True)
    p.start()
    try:
        res = q.get(timeout=timeout)
    except queue.Empty:
        p.kill()
        p.join(1)
        raise MathInputError(
            f"계산이 제한 시간({timeout:g}초) 안에 끝나지 않아 중단했습니다. 범위나 식의 크기를 줄여 보세요."
        )
    p.join(2)
    if res["ok"]:
        return res["value"]
    if res["kind"] == "input":
        raise MathInputError(res["msg"])
    raise ComputationError(res["msg"])
