"""Mutation testing: prove the validators and the scorer catch deliberate breakage.

Mutants:
  M1 wrong answer key      -> validator must reject (for every task family)
  M2 tampered image        -> erase / alter the target pixels; validator must reject
  M3 oracle scoring        -> oracle must score exactly 100 %
  M4 always-wrong model    -> must score exactly 0 %
  M5 broken scorer         -> a scorer that ignores the answer must fail the M4 check
"""

from __future__ import annotations

import json
import random

import numpy as np
from PIL import Image

from . import scenes, validate, verify
from .factory import DIFFICULTIES


def _wrong_answer(task):
    if task.options:
        return next(o for o in task.options if o != task.answer)
    if task.answer_type == "int":
        return str(int(task.answer) + 1)
    return task.answer[:-1] + str((int(task.answer[-1]) + 1) % 10)


def _tamper(img, task):
    a = np.array(img)
    fam = task.family
    if fam == "traffic_signal":
        a[np.all(a == scenes.LAMP_ON[task.answer], axis=-1)] = scenes.LAMP_OFF      # turn lamp off
    elif fam == "obstacle_zone":
        if task.answer == "none":                                                   # add an obstacle
            yb = 420; l, r = scenes.path_bounds(yb); cx = int((l + r) / 2)
            a[yb - 30:yb, cx - 15:cx + 15] = scenes.OBSTACLE["box"]
        else:
            for rgb in scenes.OBSTACLE.values():
                a[np.all(a == rgb, axis=-1)] = scenes.PATH                         # remove obstacle
    elif fam == "nearest_object":
        a[np.all(a == scenes.NEAR_OBJECTS[task.answer], axis=-1)] = scenes.SIDEWALK  # delete nearest
    elif fam == "people_count":
        a[0:30, 0:30] = scenes.SKIN[0]                                              # add an extra head
    elif fam == "bus_number":
        a[np.all(a == scenes.LED, axis=-1)] = scenes.DISPLAY_BG                    # blank display
    elif fam == "steps_count":
        rgb = tuple(task.meta["riser_rgb"])
        a[0:20, 0:60] = rgb                                                         # paint an extra riser
    return Image.fromarray(a)


def run(n_per_cell=4, seed=7, log=print):
    results = {"mutants": [], "killed": 0, "total": 0}

    def record(name, killed, detail=""):
        results["total"] += 1
        results["killed"] += bool(killed)
        results["mutants"].append({"mutant": name, "killed": bool(killed), "detail": detail})
        log(f"  {'KILLED  ' if killed else 'SURVIVED'} {name} {detail}")

    for fam, fn in scenes.FAMILIES.items():
        for diff in DIFFICULTIES:
            for i in range(n_per_cell):
                rng = random.Random(f"{seed}-{fam}-{diff}-{i}")
                img, task = fn(rng, diff)
                ok, derived, notes = validate.validate(img, task)
                if not ok:      # generator itself rejected: factory would regenerate
                    continue
                good = task.answer
                task.answer = _wrong_answer(task)
                ok1, _, _ = validate.validate(img, task)
                task.answer = good
                record(f"M1 wrong-key {fam}/{diff}#{i}", not ok1)
                ok2, d2, _ = validate.validate(_tamper(img, task), task)
                record(f"M2 tampered-image {fam}/{diff}#{i}", not ok2, f"(pixels now say {d2!r})")

    # scorer mutants on a synthetic task list
    rng = random.Random(seed)
    tasks = []
    for fam, fn in scenes.FAMILIES.items():
        for diff in DIFFICULTIES:
            img, t = fn(random.Random(f"s-{fam}-{diff}"), diff)
            tasks.append({"family": t.family, "answer": t.answer, "answer_type": t.answer_type, "options": t.options,
                          "_wrong": _wrong_answer(t)})
    oracle = sum(verify.score(t, t["answer"])["correct"] for t in tasks) / len(tasks)
    record("M3 oracle-must-score-100", oracle == 1.0, f"(oracle={oracle:.0%})")
    wrong = sum(verify.score(t, t["_wrong"])["correct"] for t in tasks) / len(tasks)
    record("M4 wrong-model-must-score-0", wrong == 0.0, f"(wrong={wrong:.0%})")

    def broken_score(task, resp):   # mutant scorer: ignores the answer entirely
        return {"correct": verify.parse(resp, task["answer_type"], task["options"]) is not None}
    bwrong = sum(broken_score(t, t["_wrong"])["correct"] for t in tasks) / len(tasks)
    record("M5 broken-scorer-detected", bwrong > 0.0, f"(broken scorer gives wrong answers {bwrong:.0%})")

    # parser robustness checks
    checks = [("Green.", "choice", ["red", "yellow", "green"], "green"),
              ("**Centre**", "choice", ["left", "centre", "right", "none"], "centre"),
              ("center", "choice", ["left", "centre", "right", "none"], "centre"),
              ("There are seven people.", "int", [], "7"),
              ("Route 413", "digits", [], "413"),
              ("red or green", "choice", ["red", "yellow", "green"], None)]
    for resp, at, opts, exp in checks:
        got = verify.parse(resp, at, opts)
        record(f"P parse {resp!r}", got == exp, f"(got {got!r}, expected {exp!r})")
    results["mutation_score"] = round(results["killed"] / results["total"], 4)
    return results


if __name__ == "__main__":
    print(json.dumps(run(), indent=2)[:2000])
