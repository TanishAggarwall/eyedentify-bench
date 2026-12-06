"""Run a model over generated tasks; resumable JSONL results."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import factory, verify
from .models import get_model


def safe(name):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)


def run(task_dir, model_spec, out_dir="results", limit=None, sleep=0.0, log=print, enhance=False):
    tasks = factory.load(task_dir)
    if limit:
        # balanced subset: round-robin over (family, difficulty) cells
        cells = {}
        for t in tasks:
            cells.setdefault((t["family"], t["difficulty"]), []).append(t)
        picked, i = [], 0
        while len(picked) < min(limit, len(tasks)):
            for v in cells.values():
                if i < len(v) and len(picked) < limit:
                    picked.append(v[i])
            i += 1
        tasks = picked
    model = get_model(model_spec)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{safe(model.name)}{'_enhanced' if enhance else ''}.jsonl"
    done = set()
    if path.exists():
        done = {json.loads(l)["id"] for l in path.read_text().splitlines() if l.strip()}
    n_ok = 0
    with open(path, "a") as f:
        for i, t in enumerate(tasks, 1):
            if t["id"] in done:
                continue
            t0 = time.time()
            try:
                img_path = str(Path(task_dir) / t["image"])
                if enhance:   # EYEDENTIFY camera-fix layer before the model sees the frame
                    from PIL import Image
                    from .enhance import enhance as _enh
                    ep = Path(task_dir) / "enhanced" / Path(t["image"]).name
                    ep.parent.mkdir(exist_ok=True)
                    if not ep.exists():
                        _enh(Image.open(img_path)).save(ep, quality=95)
                    img_path = str(ep)
                resp = model.ask(img_path, t["question"], t)
                err = None
            except Exception as e:  # keep going; record the failure
                resp, err = None, f"{type(e).__name__}: {e}"[:300]
            s = verify.score(t, resp)
            n_ok += s["correct"]
            rec = {"id": t["id"], "family": t["family"], "difficulty": t["difficulty"], "model": model.name,
                   "answer": t["answer"], "response": resp, "error": err, "latency_s": round(time.time() - t0, 2), **s}
            f.write(json.dumps(rec) + "\n")
            f.flush()
            mark = "OK " if s["correct"] else ("UNSAFE" if s["unsafe"] else "ERR")
            log(f"[{i}/{len(tasks)}] {t['id']:28s} truth={t['answer']!r:8} pred={s['pred']!r:8} {mark}"
                + (f"  ({err})" if err else ""))
            if sleep:
                time.sleep(sleep)
    return path
