import json
import os
import random
import subprocess
import sys

import pytest

from src.common.hashing import sha256_json, sha256_text
from src.common.records import (CorruptRecord, RecordConflict, read_jsonl_checked, write_jsonl_once, write_once)
from src.common.seeding import derive_seed, rng_for
from src.loop.setup import REPO_ROOT


def test_hash_ignores_key_order_and_newline_style():
    assert sha256_json({"a": 1, "b": 2}) == sha256_json({"b": 2, "a": 1})
    assert sha256_text("x\r\ny") == sha256_text("x\ny")


def test_seed_is_stable_and_independent_of_global_state():
    first = derive_seed(7, "batch", 0, 1)
    random.seed(123)
    assert derive_seed(7, "batch", 0, 1) == first
    assert derive_seed(7, "batch", 0, 2) != first
    assert rng_for(7, "a").random() == rng_for(7, "a").random()


def test_seed_does_not_depend_on_pythonhashseed():
    code = "from src.common.seeding import derive_seed; print(derive_seed(7, 'batch', 0, 1))"
    values = set()
    for hash_seed in ("0", "12345"):
        env = {**os.environ, "PYTHONHASHSEED": hash_seed}
        out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, env=env, capture_output=True, text=True)
        values.add(out.stdout.strip())
    assert len(values) == 1 and "" not in values


def test_write_once_never_overwrites(tmp_path):
    path = tmp_path / "r.json"
    assert write_once(path, {"a": 1}) is True
    assert write_once(path, {"a": 1}) is False
    with pytest.raises(RecordConflict):
        write_once(path, {"a": 2})


def test_jsonl_footer_detects_partial_file(tmp_path):
    path = tmp_path / "rows.jsonl"
    write_jsonl_once(path, [{"i": 1}, {"i": 2}])
    assert read_jsonl_checked(path) == [{"i": 1}, {"i": 2}]
    lines = path.read_text(encoding="utf-8").splitlines()
    path.write_text(lines[0] + "\n", encoding="utf-8")          # a file cut short by a crash
    with pytest.raises(CorruptRecord):
        read_jsonl_checked(path)
    assert write_jsonl_once(path, [{"i": 1}, {"i": 2}]) is True  # recomputed, not trusted
    with pytest.raises(RecordConflict):
        write_jsonl_once(path, [{"i": 9}])
