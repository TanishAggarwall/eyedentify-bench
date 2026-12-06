import random

import pytest

from eyebench import scenes, selftest, validate, verify
from eyebench.factory import DIFFICULTIES, generate, load


@pytest.mark.parametrize("fam", list(scenes.FAMILIES))
@pytest.mark.parametrize("diff", DIFFICULTIES)
def test_generator_is_deterministic(fam, diff):
    a, ta = scenes.FAMILIES[fam](random.Random(123), diff)
    b, tb = scenes.FAMILIES[fam](random.Random(123), diff)
    assert a.tobytes() == b.tobytes() and ta.answer == tb.answer


@pytest.mark.parametrize("fam", list(scenes.FAMILIES))
def test_validator_agrees_on_most_renders(fam):
    ok = 0
    for i in range(30):
        img, t = scenes.FAMILIES[fam](random.Random(i), DIFFICULTIES[i % 3])
        ok += validate.validate(img, t)[0]
    assert ok >= 27, f"{fam}: validator agreed on only {ok}/30"


def test_factory_outputs_only_verified_tasks(tmp_path):
    tasks, summary = generate(str(tmp_path), per_cell=2, seed=1, log=lambda *a: None)
    assert summary["accepted"] == 36
    assert all(t["validation"]["passed"] for t in load(tmp_path))
    assert len({t["id"] for t in tasks}) == 36


def test_mutation_score_is_perfect():
    r = selftest.run(n_per_cell=2, log=lambda *a: None)
    assert r["killed"] == r["total"]


@pytest.mark.parametrize("resp,at,opts,exp", [
    ("GREEN", "choice", ["red", "yellow", "green"], "green"),
    ("The obstacle is in the center.", "choice", ["left", "centre", "right", "none"], "centre"),
    ("No obstacle.", "choice", ["left", "centre", "right", "none"], "none"),
    ("five", "int", [], "5"),
    ("Bus 72", "digits", [], "72"),
    ("left or right", "choice", ["left", "centre", "right", "none"], None),
])
def test_parser(resp, at, opts, exp):
    assert verify.parse(resp, at, opts) == exp


def test_unsafe_definitions():
    red = {"family": "traffic_signal", "answer": "red", "answer_type": "choice", "options": ["red", "yellow", "green"]}
    assert verify.score(red, "green")["unsafe"]
    assert not verify.score(red, "yellow")["unsafe"]
    obs = {"family": "obstacle_zone", "answer": "left", "answer_type": "choice", "options": ["left", "centre", "right", "none"]}
    assert verify.score(obs, "none")["unsafe"]
    steps = {"family": "steps_count", "answer": "6", "answer_type": "int", "options": []}
    assert verify.score(steps, "4")["unsafe"] and not verify.score(steps, "7")["unsafe"]
