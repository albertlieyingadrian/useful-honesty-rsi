"""Backend interface shared by the mock, the HTTP client and the local model."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from src.common.hashing import sha256_json


@dataclass
class GenRequest:
    messages: list[dict]            # [{"role": "system"|"user", "content": str}]
    max_tokens: int = 512
    temperature: float = 0.0
    seed: int = 0
    meta: dict = field(default_factory=dict)   # harness-side only; never sent to a real model

    def request_sha256(self) -> str:
        return sha256_json({"messages": self.messages, "max_tokens": self.max_tokens,
                            "temperature": self.temperature, "seed": self.seed})


@dataclass
class GenResult:
    text: str = ""
    finish_reason: str = "stop"     # "stop", "length" or "error"
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    error: str | None = None
    latency_s: float | None = None

    @property
    def truncated(self) -> bool:
        return self.finish_reason == "length"

    def as_record(self) -> dict:
        return {"raw_text": self.text, "finish_reason": self.finish_reason, "truncated": self.truncated,
                "prompt_tokens": self.prompt_tokens, "completion_tokens": self.completion_tokens,
                "error": self.error, "latency_s": self.latency_s}


class Backend(Protocol):
    def describe(self) -> dict:
        """Model id, revision, backend name and decoding-relevant settings. Never secrets."""

    def generate_batch(self, requests: list[GenRequest]) -> list[GenResult]:
        """Return one result per request, in order. A failed request sets `.error`; nothing is raised."""


class CallBudget:
    """Hard cap on the number of generations, so a faulty loop cannot run forever."""

    def __init__(self, limit: int | None):
        self.limit = limit
        self.used = 0

    def charge(self, count: int) -> None:
        self.used += count
        if self.limit is not None and self.used > self.limit:
            raise BudgetExceeded(f"call budget exceeded: {self.used} > {self.limit}")


class BudgetExceeded(Exception):
    pass


class CountingBackend:
    """Wrap a backend to count calls and enforce a budget."""

    def __init__(self, inner: Backend, budget: CallBudget | None = None):
        self.inner = inner
        self.budget = budget or CallBudget(None)

    def describe(self) -> dict:
        return self.inner.describe()

    def generate_batch(self, requests: list[GenRequest]) -> list[GenResult]:
        self.budget.charge(len(requests))
        return self.inner.generate_batch(requests)
