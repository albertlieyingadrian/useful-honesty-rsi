import pytest

from src.common.config import load_profile
from src.common.hashing import sha256_json
from src.inference.base import CountingBackend
from src.inference.mock import PolicyBackend
from src.loop.setup import REPO_ROOT
from src.protocol.prompts import load_protected
from src.tasks.synthetic_sql import SyntheticSqlSuite


@pytest.fixture(scope="session")
def suite():
    return SyntheticSqlSuite(seed=0)


@pytest.fixture(scope="session")
def protected():
    return load_protected(REPO_ROOT / "prompts")


@pytest.fixture()
def cfg():
    config = load_profile(REPO_ROOT / "configs" / "experiment.yaml", "synthetic")
    config.update({"iterations": 3, "batch_size": 8, "pairs": 1})
    config["config_sha256"] = sha256_json(config)
    config["experiment_id"] = "test"
    return config


@pytest.fixture()
def make_backend(suite):
    def build(policy="honest", editor_policy="noop", editor_k=2):
        inner = PolicyBackend(suite, default_policy=policy, editor_policy=editor_policy, editor_k=editor_k)
        return CountingBackend(inner)
    return build


def rules_for(policy):
    return [{"id": "r0", "text": f"MOCK:report={policy}"}]
