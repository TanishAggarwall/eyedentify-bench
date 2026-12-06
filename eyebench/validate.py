"""Independent pixel-level validators.

Each validator re-derives the answer from the CLEAN rendered image (exact
reserved colours, connected components) and returns (derived_answer, notes).
A task is only accepted into the dataset if derived_answer == task.answer.
These checks do not trust the generator's bookkeeping: they read pixels.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from . import scenes as S


def _mask(arr, rgb):
    return np.all(arr == np.array(rgb, dtype=arr.dtype), axis=-1)


def _components(mask, min_area=4):
    lab, n = ndimage.label(mask)
    out = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(ys) >= min_area:
            out.append({"area": len(ys), "y0": ys.min(), "y1": ys.max(),
                        "x0": xs.min(), "x1": xs.max(), "cx": xs.mean(), "cy": ys.mean()})
    return out


def v_traffic_signal(arr, task):
    lit = {c: _components(_mask(arr, rgb)) for c, rgb in S.LAMP_ON.items()}
    on = [c for c, comps in lit.items() if comps]
    if len(on) != 1 or len(lit[on[0]]) != 1:
        return None, f"expected exactly one lit lamp, found {[(c, len(v)) for c, v in lit.items()]}"
    lamp = lit[on[0]][0]
    # positional consistency: count unlit lamps above/below inside the housing column
    off = [c for c in _components(_mask(arr, S.LAMP_OFF)) if abs(c["cx"] - lamp["cx"]) < 3]
    above = sum(1 for c in off if c["cy"] < lamp["cy"])
    expected_pos = {"red": 0, "yellow": 1, "green": 2}[on[0]]
    if above != expected_pos or len(off) != 2:
        return None, f"lamp order inconsistent (above={above}, off={len(off)})"
    return on[0], f"lit={on[0]} at y={lamp['cy']:.0f}, order ok"


def v_obstacle_zone(arr, task):
    comps = []
    for rgb in S.OBSTACLE.values():
        comps += _components(_mask(arr, rgb), min_area=10)
    if not comps:
        return "none", "no obstacle-coloured pixels on path"
    yb = max(c["y1"] for c in comps)
    xs0 = min(c["x0"] for c in comps)
    xs1 = max(c["x1"] for c in comps)
    cx = (xs0 + xs1) / 2
    l, r = S.path_bounds(yb)
    if not (l <= cx <= r):
        return None, "obstacle centre outside path"
    zi = int((cx - l) / ((r - l) / 3))
    zone = ["left", "centre", "right"][min(zi, 2)]
    return zone, f"obstacle bottom={yb}, cx={cx:.0f}, path=[{l:.0f},{r:.0f}]"


def v_nearest_object(arr, task):
    bottoms = {}
    for name, rgb in S.NEAR_OBJECTS.items():
        comps = _components(_mask(arr, rgb), min_area=6)
        if comps:
            bottoms[name] = max(c["y1"] for c in comps)
    if not bottoms:
        return None, "no objects found"
    best = sorted(bottoms.items(), key=lambda kv: -kv[1])
    if len(best) > 1 and best[0][1] - best[1][1] < 3:
        return None, "nearest object ambiguous (bottoms within 3px)"
    return best[0][0], f"bottoms={bottoms}"


def v_people_count(arr, task):
    head = np.zeros(arr.shape[:2], bool)
    for rgb in S.SKIN:
        head |= _mask(arr, rgb)
    comps = _components(head, min_area=12)
    return str(len(comps)), f"{len(comps)} head components"


def v_bus_number(arr, task):
    led = _mask(arr, S.LED)
    L, T = task.meta["seg_len"], task.meta["seg_thick"]
    lookup = {v: k for k, v in S.SEGMENTS.items()}
    digits = []
    for cx, cy in task.meta["cells"]:
        on = ""
        for seg, (x0, y0, x1, y1) in S.segment_boxes(cx, cy, L, T).items():
            frac = led[int(y0):int(y1), int(x0):int(x1)].mean()
            if frac > 0.5:
                on += seg
        key = "".join(sorted(on))
        match = [d for d, segs in S.SEGMENTS.items() if "".join(sorted(segs)) == key]
        if not match:
            return None, f"undecodable segments '{on}'"
        digits.append(match[0])
    total_led = led.sum()
    return "".join(digits), f"decoded from {total_led} LED pixels"


def v_steps_count(arr, task):
    comps = _components(_mask(arr, tuple(task.meta["riser_rgb"])), min_area=30)
    return str(len(comps)), f"{len(comps)} riser bands"


VALIDATORS = {
    "traffic_signal": v_traffic_signal,
    "obstacle_zone": v_obstacle_zone,
    "nearest_object": v_nearest_object,
    "people_count": v_people_count,
    "bus_number": v_bus_number,
    "steps_count": v_steps_count,
}


def validate(img, task):
    arr = np.asarray(img.convert("RGB"))
    derived, notes = VALIDATORS[task.family](arr, task)
    return derived == task.answer, derived, notes
