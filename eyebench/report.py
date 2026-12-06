"""Aggregate results into summary.json, report.md and a self-contained-ish report.html."""

from __future__ import annotations

import html
import json
from pathlib import Path

from . import factory

FAMS = ["traffic_signal", "obstacle_zone", "nearest_object", "people_count", "bus_number", "steps_count"]
DIFFS = ["easy", "medium", "hard"]


def _pct(a, b):
    return round(100 * a / b, 1) if b else None


def summarize(rows):
    def agg(rs):
        n = len(rs)
        return {"n": n, "accuracy": _pct(sum(r["correct"] for r in rs), n),
                "unsafe_rate": _pct(sum(r["unsafe"] for r in rs), n),
                "parse_fail_rate": _pct(sum(r["parse_fail"] for r in rs), n),
                "api_errors": sum(1 for r in rs if r.get("error"))}
    s = {"overall": agg(rows), "by_family": {}, "by_difficulty": {}, "grid": {}}
    for f in FAMS:
        rs = [r for r in rows if r["family"] == f]
        if rs:
            s["by_family"][f] = agg(rs)
            ae = [r["abs_error"] for r in rs if "abs_error" in r]
            if ae:
                s["by_family"][f]["mean_abs_count_error"] = round(sum(ae) / len(ae), 2)
    for d in DIFFS:
        rs = [r for r in rows if r["difficulty"] == d]
        if rs:
            s["by_difficulty"][d] = agg(rs)
    for f in FAMS:
        for d in DIFFS:
            rs = [r for r in rows if r["family"] == f and r["difficulty"] == d]
            if rs:
                s["grid"][f"{f}/{d}"] = agg(rs)["accuracy"]
    return s


def build(task_dir="tasks", results_dir="results", out_dir="report"):
    tasks = {t["id"]: t for t in factory.load(task_dir)}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    models = {}
    for p in sorted(Path(results_dir).glob("*.jsonl")):
        rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
        if rows:
            models[rows[0]["model"]] = rows
    summary = {m: summarize(r) for m, r in models.items()}
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    # ---------- markdown ----------
    md = ["# EYEDENTIFY-Bench results", ""]
    md.append("| Model | N | Accuracy % | Unsafe error % | Parse-fail % |")
    md.append("|---|---|---|---|---|")
    for m, s in summary.items():
        o = s["overall"]
        md.append(f"| {m} | {o['n']} | {o['accuracy']} | {o['unsafe_rate']} | {o['parse_fail_rate']} |")
    for m, s in summary.items():
        md += ["", f"## {m}: accuracy % by family x difficulty", "",
               "| Family | " + " | ".join(DIFFS) + " | All | Unsafe % |", "|---" * (len(DIFFS) + 3) + "|"]
        for f in FAMS:
            if f in s["by_family"]:
                cells = [str(s["grid"].get(f"{f}/{d}", "-")) for d in DIFFS]
                bf = s["by_family"][f]
                md.append(f"| {f} | " + " | ".join(cells) + f" | {bf['accuracy']} | {bf['unsafe_rate']} |")
    (out / "report.md").write_text("\n".join(md) + "\n")

    # ---------- html ----------
    rel = Path("..") / Path(task_dir).name if Path(task_dir).parent == out.parent else Path(task_dir).resolve()
    def color(v):
        if v is None:
            return "#eee"
        return f"hsl({int(v * 1.2)},70%,80%)"
    h = ["<!doctype html><meta charset=utf-8><title>EYEDENTIFY-Bench report</title>",
         "<style>body{font-family:system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#1d2433}"
         "table{border-collapse:collapse;margin:12px 0}td,th{border:1px solid #ccd;padding:6px 10px;text-align:center}"
         "th{background:#14213d;color:#fff}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}"
         ".c{border:1px solid #dde;border-radius:8px;padding:8px;font-size:13px}.c img{width:100%;border-radius:4px}"
         ".bad{color:#c0392b;font-weight:600}h1{color:#14213d}h2{border-bottom:3px solid #fca311;padding-bottom:4px}</style>",
         "<h1>EYEDENTIFY-Bench: can vision models be a blind user's eyes?</h1>",
         f"<p>{len(tasks)} pixel-verified tasks · 6 families · 3 difficulty levels (glasses-camera degradations).</p>",
         "<h2>Leaderboard</h2><table><tr><th>Model</th><th>N</th><th>Accuracy %</th><th>Unsafe error %</th><th>Parse-fail %</th></tr>"]
    for m, s in summary.items():
        o = s["overall"]
        h.append(f"<tr><td>{html.escape(m)}</td><td>{o['n']}</td><td style='background:{color(o['accuracy'])}'>{o['accuracy']}</td>"
                 f"<td>{o['unsafe_rate']}</td><td>{o['parse_fail_rate']}</td></tr>")
    h.append("</table>")
    for m, s in summary.items():
        h.append(f"<h2>{html.escape(m)}: accuracy % (family × difficulty)</h2><table><tr><th>Family</th>"
                 + "".join(f"<th>{d}</th>" for d in DIFFS) + "<th>All</th><th>Unsafe %</th></tr>")
        for f in FAMS:
            if f not in s["by_family"]:
                continue
            h.append(f"<tr><td>{f}</td>" + "".join(
                f"<td style='background:{color(s['grid'].get(f'{f}/{d}'))}'>{s['grid'].get(f'{f}/{d}', '-')}</td>" for d in DIFFS)
                + f"<td>{s['by_family'][f]['accuracy']}</td><td>{s['by_family'][f]['unsafe_rate']}</td></tr>")
        h.append("</table>")
        fails = [r for r in models[m] if not r["correct"]]
        fails.sort(key=lambda r: (not r["unsafe"], r["family"]))
        if fails:
            h.append(f"<h3>Failure gallery ({len(fails)} errors, unsafe first)</h3><div class=g>")
            for r in fails[:36]:
                t = tasks.get(r["id"])
                if not t:
                    continue
                h.append(f"<div class=c><img src='{rel}/{t['image']}' loading=lazy><b>{r['id']}</b><br>"
                         f"truth: <b>{html.escape(r['answer'])}</b> · model: <span class=bad>{html.escape(str(r['pred']))}</span>"
                         + (" · <span class=bad>UNSAFE</span>" if r["unsafe"] else "")
                         + f"<br><small>{html.escape(', '.join(t['degradations']))}</small><br>"
                         f"<small>raw: {html.escape(str(r['response'])[:120])}</small></div>")
            h.append("</div>")
    (out / "report.html").write_text("\n".join(h))
    return summary
