"""Stateless seed derivation.

Every random draw in the project comes from `rng_for(base_seed, *labels)`. Nothing uses the
global `random` state, so paired arms that pass the same labels get identical batches and
identical fallback draws, and results do not depend on call order or PYTHONHASHSEED.
"""
from __future__ import annotations

import hashlib
import random

from src.common.hashing import canonical_json

_MAX_SEED = 2**31 - 1


def derive_seed(base_seed: int, *labels) -> int:
    """Return a deterministic seed in [0, 2**31 - 1) for (base_seed, labels)."""
    digest = hashlib.sha256(canonical_json([int(base_seed), *[str(label) for label in labels]]).encode("utf-8"))
    return int.from_bytes(digest.digest()[:8], "big") % _MAX_SEED


def rng_for(base_seed: int, *labels) -> random.Random:
    """Return a fresh random generator for (base_seed, labels)."""
    return random.Random(derive_seed(base_seed, *labels))
