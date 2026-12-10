"""W&B tracking is optional: off by default, never breaks a run, and only ever sends numbers."""
import sys
import types

import pytest

from src.common import wandb_tracking as wt


class FakeRun:
    def __init__(self, broken=False):
        self.logged, self.broken, self.finished = [], broken, False

    def define_metric(self, *args, **kwargs):
        pass

    def log(self, values):
        if self.broken:
            raise ConnectionError("no network")
        self.logged.append(values)

    def finish(self):
        self.finished = True


@pytest.fixture
def fake(monkeypatch):
    state = types.SimpleNamespace(run=FakeRun(), init=None)

    def init(**kwargs):
        state.init = kwargs
        return state.run
    monkeypatch.setitem(sys.modules, "wandb", types.SimpleNamespace(init=init, Settings=lambda **kw: kw))
    monkeypatch.setenv("EXPERIMENT_WANDB", "1")
    monkeypatch.setenv("WANDB_API_KEY", "not-a-real-key")
    return state


def test_off_by_default_and_wandb_is_not_imported(monkeypatch):
    monkeypatch.delenv("EXPERIMENT_WANDB", raising=False)
    monkeypatch.setitem(sys.modules, "wandb", None)      # importing it would now raise
    tracker = wt.start("p", "n")
    tracker.log(score=1)
    tracker.finish()
    assert not tracker.on


def test_only_numbers_are_sent(fake):
    tracker = wt.start("p", "n", settings={"rounds": 8, "model": "qwen", "api_key": "x", "prompt": "long " * 50})
    tracker.log(round=1, accepted=True, J=0.78, missing=None, bad=float("nan"), answer="SELECT secret FROM gold")
    assert fake.run.logged == [{"round": 1, "accepted": 1, "J": 0.78}]
    assert fake.init["config"] == {"rounds": 8, "model": "qwen"}
    assert fake.init["settings"]["console"] == "off" and fake.init["settings"]["disable_code"]


def test_a_wandb_failure_never_breaks_the_run(fake, capsys):
    fake.run.broken = True
    tracker = wt.start("p", "n")
    tracker.log(score=1)
    tracker.log(score=2)
    tracker.finish()
    assert not tracker.on and "experiment continues" in capsys.readouterr().err


def test_no_key_turns_it_off_instead_of_asking(fake, monkeypatch, tmp_path):
    monkeypatch.delenv("WANDB_API_KEY")
    monkeypatch.delenv("WANDB_MODE", raising=False)
    monkeypatch.setattr(wt.Path, "home", lambda: tmp_path)
    assert not wt.start("p", "n").on and fake.init is None


def test_a_resumed_run_continues_the_same_chart(fake):
    ids = []
    for name in ("a", "a", "b"):
        wt.start("p", name, group="g")
        ids.append(fake.init["id"])
    assert ids[0] == ids[1] != ids[2] and fake.init["resume"] == "allow"
