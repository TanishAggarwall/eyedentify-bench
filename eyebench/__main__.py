"""CLI:  python -m eyebench <command>

  generate  --out tasks --per-cell 5 --seed 42
  validate  --tasks tasks                 re-check every stored clean image against its answer
  evaluate  --tasks tasks --model gemini:gemini-2.5-flash [--limit 36] [--sleep 4]
  report    --tasks tasks --results results --out report
  selftest  [--out logs]                  mutation testing of validators + scorer
  demo                                    generate -> oracle + random -> report -> selftest (no API key needed)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

from . import evaluate, factory, report, selftest, validate
from .scenes import Task


def cmd_generate(a):
    print(f"Generating {a.per_cell} tasks x 6 families x 3 difficulties (seed={a.seed}) -> {a.out}/")
    tasks, s = factory.generate(a.out, a.per_cell, a.seed)
    print(json.dumps({k: s[k] for k in ("accepted", "rejected", "seconds")}))


def cmd_validate(a):
    tasks = factory.load(a.tasks)
    bad = 0
    for t in tasks:
        img = Image.open(Path(a.tasks) / t["clean_image"])
        task = Task(t["family"], t["difficulty"], t["question"], t["answer"], t["answer_type"], t["options"], t["meta"])
        ok, derived, notes = validate.validate(img, task)
        if not ok:
            bad += 1
            print(f"FAIL {t['id']}: stored={t['answer']!r} pixels={derived!r} {notes}")
    print(f"validated {len(tasks)} tasks: {len(tasks) - bad} pass, {bad} fail")
    sys.exit(1 if bad else 0)


def cmd_evaluate(a):
    p = evaluate.run(a.tasks, a.model, a.results, a.limit, a.sleep, enhance=a.enhance)
    print(f"results -> {p}")


def cmd_report(a):
    s = report.build(a.tasks, a.results, a.out)
    for m, v in s.items():
        o = v["overall"]
        print(f"{m:35s} n={o['n']:4d} acc={o['accuracy']}% unsafe={o['unsafe_rate']}% parse_fail={o['parse_fail_rate']}%")
    print(f"report -> {a.out}/report.html")


def cmd_selftest(a):
    print("Mutation testing (each mutant must be KILLED):")
    r = selftest.run()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "mutation_report.json").write_text(json.dumps(r, indent=2))
    print(f"mutation score: {r['killed']}/{r['total']} killed ({r['mutation_score']:.1%})")
    sys.exit(0 if r["killed"] == r["total"] else 1)


def cmd_demo(a):
    ns = argparse.Namespace
    cmd_generate(ns(out="tasks", per_cell=a.per_cell, seed=42))
    for m in ("oracle", "random"):
        evaluate.run("tasks", m, "results")
    cmd_report(ns(tasks="tasks", results="results", out="report"))
    try:
        cmd_selftest(ns(out="logs"))
    except SystemExit as e:
        if e.code:
            raise


def main():
    p = argparse.ArgumentParser(prog="eyebench", description="EYEDENTIFY-Bench visual task factory")
    sp = p.add_subparsers(dest="cmd", required=True)
    g = sp.add_parser("generate"); g.add_argument("--out", default="tasks"); g.add_argument("--per-cell", type=int, default=5); g.add_argument("--seed", type=int, default=42); g.set_defaults(f=cmd_generate)
    v = sp.add_parser("validate"); v.add_argument("--tasks", default="tasks"); v.set_defaults(f=cmd_validate)
    e = sp.add_parser("evaluate"); e.add_argument("--tasks", default="tasks"); e.add_argument("--model", required=True)
    e.add_argument("--results", default="results"); e.add_argument("--limit", type=int); e.add_argument("--sleep", type=float, default=0.0); e.add_argument("--enhance", action="store_true", help="apply the camera-fix layer first"); e.set_defaults(f=cmd_evaluate)
    r = sp.add_parser("report"); r.add_argument("--tasks", default="tasks"); r.add_argument("--results", default="results"); r.add_argument("--out", default="report"); r.set_defaults(f=cmd_report)
    s = sp.add_parser("selftest"); s.add_argument("--out", default="logs"); s.set_defaults(f=cmd_selftest)
    d = sp.add_parser("demo"); d.add_argument("--per-cell", type=int, default=5); d.set_defaults(f=cmd_demo)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
