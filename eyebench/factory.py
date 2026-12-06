"""Task factory: render -> validate on clean pixels -> degrade -> write package."""

from __future__ import annotations

import hashlib
import json
import random
import time
from dataclasses import asdict
from pathlib import Path

from . import degrade, scenes, validate

DIFFICULTIES = ["easy", "medium", "hard"]


def generate(out_dir: str, per_cell: int = 5, seed: int = 42, families=None, log=print):
    """Generate `per_cell` tasks for every (family, difficulty) pair.

    Rejected renders (validator disagrees) are logged and regenerated with a new
    seed, so every accepted task has an independently verified answer.
    """
    out = Path(out_dir)
    (out / "images").mkdir(parents=True, exist_ok=True)
    (out / "clean").mkdir(parents=True, exist_ok=True)
    families = families or list(scenes.FAMILIES)
    tasks, rejects, seen = [], [], set()
    t0 = time.time()
    for fam in families:
        for diff in DIFFICULTIES:
            made, attempt = 0, 0
            while made < per_cell:
                attempt += 1
                task_seed = int(hashlib.sha256(f"{seed}-{fam}-{diff}-{attempt}".encode()).hexdigest()[:8], 16)
                rng = random.Random(task_seed)
                img, task = scenes.FAMILIES[fam](rng, diff)
                ok, derived, notes = validate.validate(img, task)
                if not ok:
                    rejects.append({"family": fam, "difficulty": diff, "seed": task_seed,
                                    "answer": task.answer, "derived": derived, "notes": notes})
                    log(f"  REJECT {fam}/{diff} seed={task_seed}: generator={task.answer!r} pixels={derived!r} ({notes})")
                    continue
                key = hashlib.sha256(img.tobytes()).hexdigest()
                if key in seen:
                    rejects.append({"family": fam, "difficulty": diff, "seed": task_seed, "notes": "duplicate image"})
                    continue
                seen.add(key)
                tid = f"{fam}-{diff}-{made:03d}"
                img.save(out / "clean" / f"{tid}.png")
                deg, fx = degrade.apply(img, diff, rng)
                deg.save(out / "images" / f"{tid}.jpg", quality=95)
                rec = asdict(task)
                rec.update({"id": tid, "seed": task_seed, "image": f"images/{tid}.jpg",
                            "clean_image": f"clean/{tid}.png", "degradations": fx,
                            "validation": {"passed": True, "derived": derived, "notes": notes}})
                rec["meta"] = json.loads(json.dumps(rec["meta"], default=str))
                tasks.append(rec)
                made += 1
            log(f"  {fam:15s} {diff:6s} accepted={per_cell} attempts={attempt}")
    with open(out / "tasks.jsonl", "w") as f:
        for t in tasks:
            f.write(json.dumps(t) + "\n")
    summary = {"seed": seed, "per_cell": per_cell, "accepted": len(tasks), "rejected": len(rejects),
               "families": families, "difficulties": DIFFICULTIES, "seconds": round(time.time() - t0, 2),
               "answer_distribution": _dist(tasks)}
    (out / "generation_log.json").write_text(json.dumps({"summary": summary, "rejects": rejects}, indent=2))
    return tasks, summary


def _dist(tasks):
    d = {}
    for t in tasks:
        d.setdefault(t["family"], {}).setdefault(t["answer"], 0)
        d[t["family"]][t["answer"]] += 1
    return d


def load(task_dir):
    with open(Path(task_dir) / "tasks.jsonl") as f:
        return [json.loads(line) for line in f]
