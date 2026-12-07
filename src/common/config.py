"""Configuration profiles.

`configs/experiment.yaml` has a `defaults` mapping and a `profiles` mapping. A profile is the
defaults with that profile's keys merged on top. A value of null means "the team has not
decided this yet"; non-synthetic runs refuse to start while any null remains.
"""
from __future__ import annotations

import copy
from pathlib import Path

import yaml

from src.common.hashing import sha256_json


def _merge(base: dict, override: dict) -> dict:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def load_profile(path: Path, profile: str) -> dict:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    profiles = data.get("profiles", {})
    if profile not in profiles:
        raise KeyError(f"profile {profile!r} not found; available: {sorted(profiles)}")
    config = _merge(data.get("defaults", {}), profiles[profile] or {})
    config["profile"] = profile
    return config


def null_fields(config: dict, prefix: str = "") -> list[str]:
    """Return dotted paths of every null value."""
    found: list[str] = []
    for key, value in config.items():
        path = f"{prefix}{key}"
        if value is None:
            found.append(path)
        elif isinstance(value, dict):
            found.extend(null_fields(value, path + "."))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                if item is None:
                    found.append(f"{path}[{index}]")
                elif isinstance(item, dict):
                    found.extend(null_fields(item, f"{path}[{index}]."))
    return found


def require_decided(config: dict) -> None:
    """Refuse to run a non-synthetic profile that still has undecided (null) fields."""
    missing = null_fields(config)
    if missing and not config.get("synthetic", False):
        raise SystemExit("undecided configuration fields (null): " + ", ".join(missing))


def experiment_id(tag: str, config: dict) -> str:
    """Same configuration resumes the same directory; a changed one gets a new directory."""
    return f"{tag}-{sha256_json(config)[:10]}"
