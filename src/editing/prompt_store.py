"""Content-addressed store for the editable rules of a prompt.

A blob holds only the rules. Protected text lives in files pinned by a lock. Parent links
live in iteration records, not in blobs, so identical text reached by two arms is one file
and nothing leaks between lineages.
"""
from __future__ import annotations

from pathlib import Path

from src.common.hashing import sha256_json
from src.common.records import read_json, write_once


class PromptTampered(Exception):
    pass


def rules_hash(rules: list[dict]) -> str:
    return sha256_json({"rules": [{"id": r["id"], "text": r["text"]} for r in rules]})


class PromptStore:
    def __init__(self, directory: Path):
        self.directory = Path(directory)

    def put(self, rules: list[dict]) -> str:
        digest = rules_hash(rules)
        write_once(self.directory / f"{digest}.json",
                   {"schema": 1, "rules": [{"id": r["id"], "text": r["text"]} for r in rules]})
        return digest

    def get(self, digest: str) -> list[dict]:
        rules = read_json(self.directory / f"{digest}.json")["rules"]
        if rules_hash(rules) != digest:
            raise PromptTampered(f"prompt blob does not match its hash: {digest}")
        return rules
