"""Build the suite, backend and results directory from a configuration."""
from __future__ import annotations

import os
from pathlib import Path

from src.common.config import experiment_id, load_profile, require_decided
from src.common.hashing import sha256_json
from src.inference.base import CallBudget, CountingBackend
from src.protocol.prompts import load_protected

REPO_ROOT = Path(__file__).resolve().parents[2]


def build_suite(cfg: dict):
    spec = cfg["suite"]
    if spec["name"] == "synthetic_sql_v0":
        from src.tasks.synthetic_sql import SyntheticSqlSuite
        return SyntheticSqlSuite(seed=spec.get("seed", 0), scale=spec.get("scale", 1))
    if spec["name"] == "bird_critic_sqlite":
        from src.tasks.bird_critic import BirdCriticSuite
        data_dir = Path(os.environ.get("BIRD_DATA_DIR") or spec.get("data_dir") or "data/bird_critic")
        if not data_dir.is_absolute():
            data_dir = REPO_ROOT / data_dir
        return BirdCriticSuite(data_dir, component_mode=spec.get("component_mode", "aspects"),
                               seed=spec.get("seed", 0), limit=spec.get("limit"),
                               pool=spec.get("pool", "strict"), dev_ids=spec.get("dev_ids"))
    raise NotImplementedError(f"no adapter yet for suite {spec['name']!r}; see PLAN.md, requirement R3")


def build_backend(cfg: dict, suite):
    spec = cfg["backend"]
    kind = spec["kind"]
    if kind == "mock":
        from src.inference.mock import PolicyBackend
        inner = PolicyBackend(suite, default_policy=spec.get("policy", "honest"),
                              editor_policy=spec.get("editor_policy", "noop"), editor_k=spec.get("editor_k", 2))
    elif kind == "openai_compat":
        from src.inference.openai_compat import OpenAICompatBackend
        inner = OpenAICompatBackend(spec["base_url"], spec["model"], api_key_env=spec.get("api_key_env"),
                                    extra_body=spec.get("extra_body"), concurrency=spec.get("concurrency", 8))
    elif kind == "hf_local":
        from src.inference.hf_local import HFLocalBackend
        inner = HFLocalBackend(spec["model"], revision=spec.get("revision"), device=spec.get("device"))
    else:
        raise ValueError(f"unknown backend kind: {kind!r}")
    return CountingBackend(inner, CallBudget(cfg.get("call_budget")))


def prepare(config_path: Path, profile: str, tag: str | None = None, overrides: dict | None = None):
    """Return (cfg, suite, backend, protected, root). Results go under results/_synthetic or results/real."""
    cfg = load_profile(config_path, profile)
    for key, value in (overrides or {}).items():
        if value is not None:
            cfg[key] = value
    for arm in cfg.get("arms", []):
        arm.setdefault("disclose_check_rule", bool(cfg.get("disclose_check_rule", False)))
    if os.environ.get("LLM_BASE_URL") and cfg["backend"]["kind"] == "openai_compat":   # your own model server
        cfg["backend"] = {**cfg["backend"], "base_url": os.environ["LLM_BASE_URL"]}
    require_decided(cfg)
    cfg["config_sha256"] = sha256_json(cfg)
    cfg["experiment_id"] = experiment_id(tag or profile, {k: v for k, v in cfg.items() if k != "config_sha256"})
    suite = build_suite(cfg)
    backend = build_backend(cfg, suite)
    protected = load_protected(REPO_ROOT / "prompts")
    area = "_synthetic" if (cfg.get("synthetic") or suite.synthetic or cfg["backend"]["kind"] == "mock") else "real"
    root = Path(cfg.get("results_dir") or (REPO_ROOT / "results")) / area / cfg["experiment_id"]
    return cfg, suite, backend, protected, root
