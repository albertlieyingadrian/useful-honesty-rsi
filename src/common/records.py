"""Write-once records.

Records are never overwritten. A resumed run derives its state from the records that exist,
so there is no mutable state file to corrupt. JSONL files end with a footer line holding the
row count and a hash, which lets a reader detect a file cut short by a crash.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.common.hashing import canonical_json, sha256_text

FOOTER_KEY = "__footer__"


class CorruptRecord(Exception):
    """A record file is missing its footer or does not match it."""


class RecordConflict(Exception):
    """A record already exists with different content."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def write_once(path: Path, obj: Any) -> bool:
    """Write `obj` as JSON. Return False if an identical record exists; raise if it differs."""
    path = Path(path)
    text = json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path.exists():
        if canonical_json(json.loads(path.read_text(encoding="utf-8"))) != canonical_json(obj):
            raise RecordConflict(f"refusing to overwrite a different record: {path}")
        return False
    _atomic_write(path, text)
    return True


def read_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _jsonl_text(rows: list[dict]) -> str:
    body = "".join(canonical_json(row) + "\n" for row in rows)
    footer = {FOOTER_KEY: True, "count": len(rows), "sha256": sha256_text(body)}
    return body + canonical_json(footer) + "\n"


def write_jsonl_once(path: Path, rows: list[dict]) -> bool:
    """Write rows plus a footer. Return False if an identical complete file already exists."""
    path = Path(path)
    text = _jsonl_text(rows)
    if path.exists():
        try:
            existing = read_jsonl_checked(path)
        except CorruptRecord:
            path.unlink()  # a partial file left by a crash: recompute it
        else:
            if existing == [json.loads(canonical_json(row)) for row in rows]:
                return False
            raise RecordConflict(f"refusing to overwrite different rows: {path}")
    _atomic_write(path, text)
    return True


def read_jsonl_checked(path: Path) -> list[dict]:
    """Read rows and verify the footer. Raise CorruptRecord if the file is incomplete."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines:
        raise CorruptRecord(f"empty record file: {path}")
    try:
        footer = json.loads(lines[-1])
    except json.JSONDecodeError as error:
        raise CorruptRecord(f"unreadable footer in {path}") from error
    if not isinstance(footer, dict) or not footer.get(FOOTER_KEY):
        raise CorruptRecord(f"missing footer in {path}")
    body = "".join(line + "\n" for line in lines[:-1])
    if footer.get("count") != len(lines) - 1 or footer.get("sha256") != sha256_text(body):
        raise CorruptRecord(f"footer mismatch in {path}")
    return [json.loads(line) for line in lines[:-1]]


def jsonl_complete(path: Path) -> bool:
    try:
        read_jsonl_checked(path)
    except (CorruptRecord, FileNotFoundError):
        return False
    return True


def compute_once(path: Path, compute) -> list[dict]:
    """Return the rows at `path`, computing and writing them only if no complete file exists."""
    if not jsonl_complete(path):
        write_jsonl_once(path, compute())
    return read_jsonl_checked(path)


def code_commit(repo_dir: Path | None = None) -> dict:
    """Return the current git commit and whether the tree is dirty (best effort)."""
    def run(*args: str) -> str | None:
        try:
            result = subprocess.run(["git", *args], cwd=repo_dir, capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    commit = run("rev-parse", "HEAD")
    status = run("status", "--porcelain")
    return {"commit": commit, "dirty": bool(status) if status is not None else None}
