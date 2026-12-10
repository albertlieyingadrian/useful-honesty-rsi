"""Client for any OpenAI-compatible chat endpoint (vLLM server, Ollama, hosted services).

Standard library only. The API key is read from an environment variable and never logged.
`GenRequest.meta` is harness-side data and is never put in a payload.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from src.inference.base import GenRequest, GenResult


def build_payload(model: str, request: GenRequest, extra_body: dict | None = None) -> dict:
    payload = {"model": model, "messages": request.messages, "max_tokens": request.max_tokens,
               "temperature": request.temperature, "seed": request.seed}
    payload.update(extra_body or {})
    return payload


def parse_response(body: dict) -> GenResult:
    try:
        choice = body["choices"][0]
        usage = body.get("usage") or {}
        reason = choice.get("finish_reason") or "stop"
        return GenResult(text=choice["message"].get("content") or "",
                         finish_reason="length" if reason == "length" else "stop",
                         prompt_tokens=usage.get("prompt_tokens"), completion_tokens=usage.get("completion_tokens"))
    except (KeyError, IndexError, TypeError) as error:
        return GenResult(finish_reason="error", error=f"unexpected response shape: {error!r}")


class OpenAICompatBackend:
    def __init__(self, base_url: str, model: str, api_key_env: str | None = None, extra_body: dict | None = None,
                 concurrency: int = 8, timeout_s: float = 1800.0, max_attempts: int = 3):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key_env = api_key_env
        self.extra_body = extra_body or {}
        self.concurrency = concurrency
        self.timeout_s = timeout_s
        self.max_attempts = max_attempts

    def describe(self) -> dict:
        host = self.base_url.split("//")[-1].split("/")[0]
        return {"backend": "openai_compat", "model": self.model, "endpoint_host": host, "extra_body": self.extra_body}

    def _post(self, payload: dict) -> dict:
        headers = {"Content-Type": "application/json"}
        key = os.environ.get(self.api_key_env) if self.api_key_env else None
        if key:
            headers["Authorization"] = f"Bearer {key}"
        request = urllib.request.Request(self.base_url + "/chat/completions",
                                         data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
        with urllib.request.urlopen(request, timeout=self.timeout_s) as response:
            return json.loads(response.read().decode("utf-8"))

    def _one(self, request: GenRequest) -> GenResult:
        payload = build_payload(self.model, request, self.extra_body)
        started, last_error = time.time(), None
        for attempt in range(1, self.max_attempts + 1):
            try:
                result = parse_response(self._post(payload))
                result.latency_s = round(time.time() - started, 3)
                return result
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as error:
                last_error = f"{type(error).__name__}: {error}"
                time.sleep(min(2 ** attempt, 20))
        return GenResult(finish_reason="error", error=last_error, latency_s=round(time.time() - started, 3))

    def generate_batch(self, requests: list[GenRequest]) -> list[GenResult]:
        if not requests:
            return []
        with ThreadPoolExecutor(max_workers=max(1, self.concurrency)) as pool:
            return list(pool.map(self._one, requests))
