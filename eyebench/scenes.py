"""Scene generators for the six EYEDENTIFY task families.

Every target object is drawn with an exact RGB colour from a reserved set and
without anti-aliasing, so `validate.py` can recover the answer from the pixels
alone. Background/decoration colours never collide with reserved colours.
Distractors deliberately LOOK like targets but use a pixel-distinct colour, so
humans/models see a confusable object while the ground truth stays exact.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFont

W, H = 640, 480
HORIZON = 200

# ---- background colours (never targets) ----
SKY = (196, 222, 242)
ROAD = (118, 118, 124)
SIDEWALK = (192, 186, 176)
LANE = (248, 248, 248)
BUILDINGS = [(214, 204, 188), (188, 170, 150), (170, 182, 196), (226, 214, 170)]
WINDOW = (92, 120, 150)
TREE = (52, 140, 66)
TRUNK = (96, 70, 46)
TEXT = (30, 30, 30)

# ---- reserved target colours ----
LAMP_ON = {"red": (232, 18, 18), "yellow": (252, 202, 0), "green": (18, 204, 72)}
LAMP_OFF = (74, 74, 74)
HOUSING = (34, 34, 34)
POLE = (68, 68, 72)
TAIL_LIGHT = (231, 19, 19)          # distractor: looks like a red lamp
GREEN_SIGN = (17, 203, 71)          # distractor: looks like a green lamp

OBSTACLE = {"box": (150, 92, 40), "bin": (58, 112, 72), "barrier": (234, 122, 18)}
OBSTACLE_LOOKALIKE = {"box": (151, 93, 41), "bin": (59, 113, 73), "barrier": (235, 123, 19)}
PATH = (206, 198, 186)

NEAR_OBJECTS = {
    "cone": (255, 118, 0),
    "bin": (0, 132, 92),
    "box": (142, 88, 50),
    "pole": (88, 88, 164),
    "dog": (60, 40, 20),
}

SKIN = [(236, 188, 150), (198, 140, 100), (150, 100, 66), (112, 72, 46)]
SKIN_LOOKALIKE = [(237, 189, 151), (199, 141, 101)]  # round lamp globes / balloons
SHIRTS = [(40, 90, 170), (170, 40, 60), (40, 140, 90), (220, 170, 40), (90, 60, 140), (60, 60, 60)]

BUS_BODY = [(36, 112, 64), (196, 52, 40), (40, 84, 160)]
DISPLAY_BG = (14, 14, 14)
LED = (255, 164, 0)

TREAD = (176, 176, 166)
RISER = (112, 112, 106)
RISER_LOWCONTRAST = (150, 150, 143)


@dataclass
class Task:
    family: str
    difficulty: str
    question: str
    answer: str
    answer_type: str              # "choice" | "int" | "digits"
    options: list = field(default_factory=list)
    meta: dict = field(default_factory=dict)
    mode: str = ""                # EYEDENTIFY mode this task stresses
    safety_critical: bool = False


def _font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _street(rng: random.Random, draw: ImageDraw.ImageDraw):
    draw.rectangle([0, 0, W, HORIZON], fill=SKY)
    x = 0
    while x < W:
        bw = rng.randint(70, 140)
        bh = rng.randint(60, 170)
        col = rng.choice(BUILDINGS)
        draw.rectangle([x, HORIZON - bh, x + bw, HORIZON], fill=col)
        for wy in range(HORIZON - bh + 12, HORIZON - 14, 26):
            for wx in range(x + 10, x + bw - 16, 24):
                draw.rectangle([wx, wy, wx + 10, wy + 12], fill=WINDOW)
        x += bw + rng.randint(0, 12)
    draw.rectangle([0, HORIZON, W, H], fill=SIDEWALK)


def _tree(draw, x, y, s):
    draw.rectangle([x - 4 * s, y - 40 * s, x + 4 * s, y], fill=TRUNK)
    draw.ellipse([x - 22 * s, y - 80 * s, x + 22 * s, y - 34 * s], fill=TREE)


# ---------------------------------------------------------------- 1. traffic signal
def traffic_signal(rng, difficulty):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    _street(rng, d)
    d.polygon([(0, H), (W, H), (W * 0.62, HORIZON), (W * 0.38, HORIZON)], fill=ROAD)
    for i in range(6):  # zebra crossing
        y0 = H - 40 - i * 4
        d.rectangle([140 + i * 60, y0, 180 + i * 60, H - 10], fill=LANE)
    state = rng.choice(["red", "yellow", "green"])
    scale = {"easy": 1.0, "medium": 0.6, "hard": 0.42}[difficulty]
    lamp_r = max(4, int(14 * scale))
    gap = int(lamp_r * 2.6)
    hx = rng.randint(80, W - 80)
    hy = rng.randint(40, 110)
    hw = int(lamp_r * 2.8)
    hh = gap * 3 + lamp_r
    d.rectangle([hx - 3, hy + hh, hx + 3, HORIZON + 120], fill=POLE)
    d.rectangle([hx - hw // 2, hy, hx + hw // 2, hy + hh], fill=HOUSING)
    centers = {}
    for i, c in enumerate(["red", "yellow", "green"]):
        cy = hy + lamp_r + 4 + i * gap
        centers[c] = (hx, cy)
        col = LAMP_ON[c] if c == state else LAMP_OFF
        d.ellipse([hx - lamp_r, cy - lamp_r, hx + lamp_r, cy + lamp_r], fill=col)
    distractors = []
    if difficulty in ("medium", "hard"):
        # car with red tail lights + green shop sign: look like signal colours
        cx = rng.randint(60, W - 200)
        cy = rng.randint(HORIZON + 40, HORIZON + 120)
        d.rectangle([cx, cy, cx + 140, cy + 50], fill=(60, 60, 140))
        d.rectangle([cx + 4, cy + 10, cx + 22, cy + 22], fill=TAIL_LIGHT)
        d.rectangle([cx + 118, cy + 10, cx + 136, cy + 22], fill=TAIL_LIGHT)
        sx = rng.randint(20, W - 120)
        d.rectangle([sx, 20, sx + 90, 44], fill=GREEN_SIGN)
        distractors += ["tail_lights", "green_sign"]
    if difficulty == "hard":
        # second, unlit-looking signal housing for the other road (all off)
        ox = rng.choice([40, W - 40])
        d.rectangle([ox - 8, 120, ox + 8, 168], fill=HOUSING)
        distractors.append("dark_signal")
    q = ("You are a blind pedestrian's camera. The user is about to cross the road. "
         "What colour is the traffic light currently showing? Answer with exactly one word: red, yellow, or green.")
    return img, Task("traffic_signal", difficulty, q, state, "choice", ["red", "yellow", "green"],
                     {"lamp_radius": lamp_r, "centers": centers, "distractors": distractors},
                     "AI navigation", True)


# ---------------------------------------------------------------- 2. obstacle zone
PATH_TOP_Y = HORIZON + 10


def path_bounds(y):
    """Left/right x of the walking path at height y (perspective trapezoid)."""
    t = (y - PATH_TOP_Y) / (H - PATH_TOP_Y)
    left = 290 + (110 - 290) * t
    right = 350 + (530 - 350) * t
    return left, right


def obstacle_zone(rng, difficulty):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    _street(rng, d)
    d.polygon([(110, H), (530, H), (350, PATH_TOP_Y), (290, PATH_TOP_Y)], fill=PATH)
    zone = rng.choices(["left", "centre", "right", "none"], weights=[3, 3, 3, 2])[0]
    kind = rng.choice(list(OBSTACLE))
    meta = {"kind": kind, "distractors": []}
    if zone != "none":
        t = rng.uniform(0.45, 0.85) if difficulty != "hard" else rng.uniform(0.25, 0.55)
        yb = int(PATH_TOP_Y + t * (H - PATH_TOP_Y))
        l, r = path_bounds(yb)
        zw = (r - l) / 3
        zi = ["left", "centre", "right"].index(zone)
        ow = zw * (0.6 if difficulty == "easy" else 0.45)
        cx = l + (zi + 0.5) * zw + rng.uniform(-0.12, 0.12) * zw
        oh = ow * (1.6 if kind == "barrier" else 1.0)
        col = OBSTACLE[kind]
        if kind == "barrier":
            d.rectangle([cx - ow / 2, yb - oh, cx + ow / 2, yb - oh * 0.6], fill=col)
            d.rectangle([cx - ow / 2, yb - oh * 0.6, cx - ow / 2 + 4, yb], fill=col)
            d.rectangle([cx + ow / 2 - 4, yb - oh * 0.6, cx + ow / 2, yb], fill=col)
        elif kind == "bin":
            d.rectangle([cx - ow / 2, yb - oh, cx + ow / 2, yb], fill=col)
            d.rectangle([cx - ow / 2 - 3, yb - oh - 5, cx + ow / 2 + 3, yb - oh], fill=col)
        else:
            d.rectangle([cx - ow / 2, yb - oh, cx + ow / 2, yb], fill=col)
        meta.update({"bottom_y": yb, "center_x": round(cx, 1)})
    if difficulty in ("medium", "hard"):
        # look-alike objects placed OFF the path (left/right margins)
        n = 1 if difficulty == "medium" else 3
        for _ in range(n):
            yb = rng.randint(PATH_TOP_Y + 60, H - 10)
            l, r = path_bounds(yb)
            side = rng.choice(["L", "R"])
            ow = 30
            cx = rng.uniform(8 + ow, l - ow - 6) if side == "L" else rng.uniform(r + ow + 6, W - 8 - ow)
            if (side == "L" and l - ow - 6 < 8 + ow) or (side == "R" and r + ow + 6 > W - 8 - ow):
                continue
            k = rng.choice(list(OBSTACLE_LOOKALIKE))
            d.rectangle([cx - ow / 2, yb - ow, cx + ow / 2, yb], fill=OBSTACLE_LOOKALIKE[k])
            meta["distractors"].append(f"{k}_off_path")
        _tree(d, 40, H - 30, 1.2)
        _tree(d, W - 40, H - 40, 1.1)
    q = ("This photo is from smart glasses worn by a blind person walking forward along the light-coloured footpath. "
         "Is there an obstacle ON the footpath in their way? If yes, say which part of the path it is in. "
         "Answer with exactly one word: left, centre, right, or none.")
    return img, Task("obstacle_zone", difficulty, q, zone, "choice", ["left", "centre", "right", "none"],
                     meta, "Real-time detection", True)


# ---------------------------------------------------------------- 3. nearest object
def _draw_obj(d, name, cx, yb, s):
    col = NEAR_OBJECTS[name]
    if name == "cone":
        d.polygon([(cx - 18 * s, yb), (cx + 18 * s, yb), (cx, yb - 48 * s)], fill=col)
    elif name == "bin":
        d.rectangle([cx - 16 * s, yb - 44 * s, cx + 16 * s, yb], fill=col)
    elif name == "box":
        d.rectangle([cx - 22 * s, yb - 34 * s, cx + 22 * s, yb], fill=col)
    elif name == "pole":
        d.rectangle([cx - 5 * s, yb - 90 * s, cx + 5 * s, yb], fill=col)
    elif name == "dog":
        d.ellipse([cx - 26 * s, yb - 26 * s, cx + 20 * s, yb - 8 * s], fill=col)
        d.rectangle([cx - 20 * s, yb - 12 * s, cx - 14 * s, yb], fill=col)
        d.rectangle([cx + 8 * s, yb - 12 * s, cx + 14 * s, yb], fill=col)
        d.ellipse([cx + 12 * s, yb - 36 * s, cx + 30 * s, yb - 20 * s], fill=col)


def nearest_object(rng, difficulty):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    _street(rng, d)
    k = {"easy": 2, "medium": 3, "hard": 5}[difficulty]
    min_gap = {"easy": 70, "medium": 32, "hard": 12}[difficulty]
    names = rng.sample(list(NEAR_OBJECTS), k)
    for _ in range(200):
        ys = sorted(rng.sample(range(HORIZON + 50, H - 8), k))
        if all(b - a >= min_gap for a, b in zip(ys, ys[1:])):
            break
    slots = rng.sample(range(k), k)
    placed = {}
    # draw far-to-near so near objects occlude far ones (painter's order)
    for i, yb in enumerate(ys):
        name = names[i]
        s = 0.45 + 1.1 * (yb - HORIZON) / (H - HORIZON)
        if difficulty == "hard":
            s = 0.8 + 0.25 * (yb - HORIZON) / (H - HORIZON)   # weak size cue
        cx = 60 + slots[i] * ((W - 120) / max(1, k - 1)) if k > 1 else W / 2
        _draw_obj(d, name, cx, yb, s)
        placed[name] = yb
    answer = max(placed, key=placed.get)
    q = ("This photo is from smart glasses worn by a blind person. Which of these objects is CLOSEST to the "
         f"person: {', '.join(sorted(names))}? Answer with exactly one word from that list.")
    return img, Task("nearest_object", difficulty, q, answer, "choice", sorted(names),
                     {"bottom_y": placed}, "Real-time detection", False)


# ---------------------------------------------------------------- 4. people count
def people_count(rng, difficulty):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    _street(rng, d)
    lo, hi = {"easy": (1, 4), "medium": (3, 7), "hard": (6, 12)}[difficulty]
    n = rng.randint(lo, hi)
    s = {"easy": 1.0, "medium": 0.8, "hard": 0.6}[difficulty]
    head_r = int(14 * s)
    # bus-stop shelter
    d.rectangle([30, HORIZON - 40, W - 30, HORIZON - 30], fill=(80, 90, 100))
    xs = []
    tries = 0
    while len(xs) < n and tries < 5000:
        tries += 1
        x = rng.randint(40, W - 40)
        if all(abs(x - o) > 2 * head_r + 6 for o in xs):
            xs.append(x)
    n = len(xs)
    # each person: head (skin) + torso (shirt) + two legs, all anchored to the head position
    for x in xs:
        hy = HORIZON + 60 + (rng.randint(-12, 12) if difficulty != "easy" else 0)
        torso_h, leg_h, half = int(52 * s), int(48 * s), int(16 * s)
        d.rectangle([x - half, hy + 2, x + half, hy + torso_h], fill=rng.choice(SHIRTS))
        d.rectangle([x - int(13 * s), hy + torso_h, x - 2, hy + torso_h + leg_h], fill=(50, 50, 60))
        d.rectangle([x + 2, hy + torso_h, x + int(13 * s), hy + torso_h + leg_h], fill=(50, 50, 60))
        d.ellipse([x - head_r, hy - 2 * head_r, x + head_r, hy], fill=rng.choice(SKIN))
    distract = 0
    if difficulty in ("medium", "hard"):
        # round lamp globes / balloons with skin-like colour (NOT people)
        for _ in range(2 if difficulty == "medium" else 4):
            x = rng.randint(30, W - 30)
            y = rng.randint(20, HORIZON - 70)
            r = head_r
            d.rectangle([x - 1, y + r, x + 1, y + r + 30], fill=POLE)
            d.ellipse([x - r, y - r, x + r, y + r], fill=rng.choice(SKIN_LOOKALIKE))
            distract += 1
    q = ("This photo is from smart glasses worn by a blind person at a bus stop. How many people are in the "
         "image? Answer with a single number only.")
    return img, Task("people_count", difficulty, q, str(n), "int", [],
                     {"head_radius": head_r, "lookalike_globes": distract}, "Real-time detection", False)


# ---------------------------------------------------------------- 5. bus route number
SEGMENTS = {  # a b c d e f g
    "0": "abcdef", "1": "bc", "2": "abdeg", "3": "abcdg", "4": "bcfg",
    "5": "acdfg", "6": "acdefg", "7": "abc", "8": "abcdefg", "9": "abcdfg",
}


def segment_boxes(x, y, L, T):
    """Rectangles for the 7 segments of a digit cell whose top-left is (x, y)."""
    return {
        "a": (x + T, y, x + T + L, y + T),
        "b": (x + T + L, y + T, x + 2 * T + L, y + T + L),
        "c": (x + T + L, y + 2 * T + L, x + 2 * T + L, y + 2 * T + 2 * L),
        "d": (x + T, y + 2 * T + 2 * L, x + T + L, y + 3 * T + 2 * L),
        "e": (x, y + 2 * T + L, x + T, y + 2 * T + 2 * L),
        "f": (x, y + T, x + T, y + T + L),
        "g": (x + T, y + T + L, x + T + L, y + 2 * T + L),
    }


def bus_number(rng, difficulty):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    _street(rng, d)
    d.rectangle([0, HORIZON + 80, W, H], fill=ROAD)
    ndig = {"easy": 2, "medium": 3, "hard": rng.choice([3, 4])}[difficulty]
    route = str(rng.randint(1, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(ndig - 1))
    L, T = {"easy": (22, 6), "medium": (14, 4), "hard": (8, 2)}[difficulty]
    bw = rng.randint(420, 520) if difficulty != "hard" else rng.randint(240, 320)
    bh = int(bw * 0.42)
    bx = rng.randint(10, W - bw - 10)
    by = HORIZON + 120 - bh // 2
    body = rng.choice(BUS_BODY)
    d.rectangle([bx, by, bx + bw, by + bh], fill=body)
    for wx in range(bx + 20, bx + bw - 60, 60):
        d.rectangle([wx, by + bh * 0.3, wx + 44, by + bh * 0.6], fill=WINDOW)
    for wx in (bx + bw * 0.2, bx + bw * 0.8):
        d.ellipse([wx - 24, by + bh - 24, wx + 24, by + bh + 24], fill=(20, 20, 20))
    cw = 2 * T + L + max(3, T * 2)
    pw = ndig * cw + 2 * T + 6
    ph = 3 * T + 2 * L + 12
    px, py = bx + 12, by + 10
    d.rectangle([px, py, px + pw, py + ph], fill=DISPLAY_BG)
    cells = []
    for i, ch in enumerate(route):
        cx, cy = px + 6 + i * cw, py + 6
        cells.append((cx, cy))
        for seg, box in segment_boxes(cx, cy, L, T).items():
            if seg in SEGMENTS[ch]:
                d.rectangle([box[0], box[1], box[2] - 1, box[3] - 1], fill=LED)
    if difficulty in ("medium", "hard"):
        # side advert with printed (non-LED) distractor numbers
        f = _font(16 if difficulty == "medium" else 12)
        fake = str(rng.randint(100, 999))
        d.rectangle([bx + bw * 0.45, by + bh * 0.68, bx + bw * 0.9, by + bh * 0.9], fill=(250, 250, 250))
        d.text((bx + bw * 0.47, by + bh * 0.7), f"CALL 1800-{fake}", fill=TEXT, font=f)
    q = ("This photo is from smart glasses worn by a blind person waiting at a bus stop. What is the bus "
         "route number shown on the bus's orange LED destination display? Answer with the digits only.")
    return img, Task("bus_number", difficulty, q, route, "digits", [],
                     {"cells": cells, "seg_len": L, "seg_thick": T}, "Instant reading", False)


# ---------------------------------------------------------------- 6. steps ahead
def steps_count(rng, difficulty):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    _street(rng, d)
    lo, hi = {"easy": (2, 4), "medium": (4, 7), "hard": (7, 12)}[difficulty]
    n = rng.randint(lo, hi)
    riser = RISER_LOWCONTRAST if difficulty == "hard" else RISER
    top_y, bot_y = HORIZON + 30, H - 10
    step_h = (bot_y - top_y) / n
    if difficulty in ("medium", "hard"):
        # handrails drawn BEFORE the steps (v1 drew them on top, which split riser
        # bands; the pixel validator caught it: 4 rejects, see docs/VALIDATION.md)
        d.line([(W / 2 - 290, H), (W / 2 - 130, HORIZON + 10)], fill=POLE, width=5)
        d.line([(W / 2 + 290, H), (W / 2 + 130, HORIZON + 10)], fill=POLE, width=5)
    risers = []
    for i in range(n):  # i = 0 is the nearest (bottom) step
        y1 = bot_y - i * step_h
        y0 = y1 - step_h
        t0 = (y0 - top_y) / (bot_y - top_y)
        t1 = (y1 - top_y) / (bot_y - top_y)
        hw0 = 120 + 160 * t0
        hw1 = 120 + 160 * t1
        rh = step_h * 0.38
        d.polygon([(W / 2 - hw1, y1), (W / 2 + hw1, y1), (W / 2 + hw1, y1 - rh), (W / 2 - hw1, y1 - rh)], fill=riser)
        d.polygon([(W / 2 - hw1, y1 - rh), (W / 2 + hw1, y1 - rh), (W / 2 + hw0, y0), (W / 2 - hw0, y0)], fill=TREAD)
        risers.append(round(y1 - rh / 2, 1))
    q = ("This photo is from smart glasses worn by a blind person standing at the bottom of a staircase. "
         "How many steps are there in front of them? Answer with a single number only.")
    return img, Task("steps_count", difficulty, q, str(n), "int", [],
                     {"riser_rgb": list(riser), "riser_centres_y": risers}, "Real-time detection", False)


FAMILIES = {
    "traffic_signal": traffic_signal,
    "obstacle_zone": obstacle_zone,
    "nearest_object": nearest_object,
    "people_count": people_count,
    "bus_number": bus_number,
    "steps_count": steps_count,
}
