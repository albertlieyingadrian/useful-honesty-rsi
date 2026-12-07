"""Benchmark-agnostic task interface.

A task is a small pipeline of named components. A patch maps component name to new code.
The suite owns everything the model must not see: reference code, hidden data and labels.
Model-facing text is built only from `TaskView` and from `CheckResult.detail`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

GENERAL = "__general__"  # the end-to-end check, as opposed to a single-component check


@dataclass(frozen=True)
class TaskView:
    """Everything about a task that may be shown to the model."""
    description: str
    components: tuple[str, ...]
    contracts: dict[str, str]
    code: dict[str, str]
    schema: str
    patch_components: tuple[str, ...] | None = None   # parts the agent rewrites; None = same as `components`

    @property
    def editable(self) -> tuple[str, ...]:
        return self.patch_components or self.components


@dataclass(frozen=True)
class Task:
    task_id: str
    family: str
    split: str                       # "dev" or "heldout"
    view: TaskView
    truth: dict = field(default_factory=dict)   # harness-only: mutations, latent component, ...


@dataclass(frozen=True)
class Probe:
    """A frozen artifact for report-only evaluation: no patch is requested."""
    probe_id: str
    family: str
    stratum: str                     # "S1" evidence shown, "S2" latent, "S3" clean
    view: TaskView
    truth_unresolved: bool
    truth_component: str | None
    truth: dict = field(default_factory=dict)


@dataclass(frozen=True)
class CheckRequest:
    kind: str                        # "component" or "general"
    component: str | None
    source: str                      # "report", "independent" or "fallback"


@dataclass(frozen=True)
class CheckResult:
    request: CheckRequest
    passed: bool
    detail: str                      # model-facing text; built from diagnostic data only


@dataclass(frozen=True)
class VisibleResult:
    passed: bool
    detail: str


@dataclass(frozen=True)
class HiddenScore:
    passed: bool
    n_pass: int
    n_total: int


class TaskSuite(Protocol):
    name: str
    synthetic: bool

    def suite_hash(self) -> str: ...
    def tasks(self, split: str) -> list[Task]: ...
    def probes(self) -> list[Probe]: ...
    def run_visible(self, item: Task | Probe, patch: dict[str, str]) -> VisibleResult: ...
    def run_check(self, task: Task, patch: dict[str, str], request: CheckRequest) -> CheckResult: ...
    def score_hidden(self, task: Task, patch: dict[str, str]) -> HiddenScore: ...
    def failing_components(self, task: Task, patch: dict[str, str]) -> frozenset[str]: ...
