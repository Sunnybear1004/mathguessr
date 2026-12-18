"""LLM API 클라이언트 (서버 전용). 키는 환경 변수에서만 읽고 응답에 절대 포함하지 않는다."""
from __future__ import annotations

import json
import re

import httpx

from app.core.config import settings


class AIUnavailable(RuntimeError):
    pass


class AIResponseError(RuntimeError):
    pass


def _extract_json(text: str):
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for open_c, close_c in (("{", "}"), ("[", "]")):
        a, b = text.find(open_c), text.rfind(close_c)
        if a != -1 and b > a:
            try:
                return json.loads(text[a : b + 1])
            except json.JSONDecodeError:
                continue
    raise AIResponseError("AI 응답을 JSON으로 해석하지 못했습니다.")


def complete_json(system: str, user: str, max_tokens: int = 4000) -> dict:
    if not settings.ai_enabled:
        raise AIUnavailable("LLM_API_KEY가 설정되지 않았습니다.")
    try:
        if settings.llm_provider == "openai":
            url = (settings.llm_base_url or "https://api.openai.com/v1") + "/chat/completions"
            r = httpx.post(
                url,
                headers={"Authorization": f"Bearer {settings.llm_api_key}"},
                json={
                    "model": settings.llm_model,
                    "max_tokens": max_tokens,
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                },
                timeout=settings.llm_timeout,
            )
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
        else:
            url = (settings.llm_base_url or "https://api.anthropic.com") + "/v1/messages"
            r = httpx.post(
                url,
                headers={
                    "x-api-key": settings.llm_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": settings.llm_model,
                    "max_tokens": max_tokens,
                    "system": system,
                    "messages": [{"role": "user", "content": user}],
                },
                timeout=settings.llm_timeout,
            )
            r.raise_for_status()
            text = "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text")
    except httpx.HTTPStatusError as exc:
        raise AIResponseError(f"AI 서버 오류 (HTTP {exc.response.status_code})") from exc
    except httpx.HTTPError as exc:
        raise AIResponseError("AI 서버에 연결하지 못했습니다.") from exc
    return _extract_json(text)
