"""Glasses-camera degradations, applied AFTER validation of the clean render.

They model what a head-worn camera really sees: walking motion blur, dusk /
indoor low light, sun glare, sensor noise and aggressive JPEG compression
(the glasses stream frames over a phone link)."""

from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageEnhance
from scipy import ndimage


def motion_blur(img, k):
    a = np.asarray(img).astype(np.float32)
    a = ndimage.uniform_filter1d(a, size=k, axis=1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def low_light(img, f):
    return ImageEnhance.Brightness(img).enhance(f)


def glare(img, rng, strength):
    w, h = img.size
    gx, gy = rng.uniform(0.1, 0.9) * w, rng.uniform(0.0, 0.4) * h
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt((xx - gx) ** 2 + (yy - gy) ** 2)
    g = strength * np.exp(-(r / (0.35 * w)) ** 2)
    a = np.asarray(img).astype(np.float32)
    a = a + g[..., None] * (255 - a)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def noise(img, rng, sigma):
    a = np.asarray(img).astype(np.float32)
    nrng = np.random.default_rng(rng.randint(0, 2**31))
    a = a + nrng.normal(0, sigma, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def jpeg(img, q):
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=q)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def apply(img, difficulty, rng):
    """Return (degraded_image, list_of_applied_effects)."""
    fx = []
    if difficulty == "easy":
        return jpeg(img, 92), ["jpeg92"]
    if difficulty == "medium":
        choice = rng.choice(["blur", "lowlight", "noise"])
        if choice == "blur":
            k = rng.randint(4, 7); img = motion_blur(img, k); fx.append(f"motion_blur{k}")
        elif choice == "lowlight":
            f = round(rng.uniform(0.5, 0.65), 2); img = low_light(img, f); fx.append(f"low_light{f}")
        else:
            s = rng.randint(8, 14); img = noise(img, rng, s); fx.append(f"noise{s}")
        img = jpeg(img, 70); fx.append("jpeg70")
        return img, fx
    # hard: stacked degradations
    k = rng.randint(7, 12); img = motion_blur(img, k); fx.append(f"motion_blur{k}")
    f = round(rng.uniform(0.35, 0.5), 2); img = low_light(img, f); fx.append(f"low_light{f}")
    if rng.random() < 0.6:
        g = round(rng.uniform(0.4, 0.7), 2); img = glare(img, rng, g); fx.append(f"glare{g}")
    s = rng.randint(12, 20); img = noise(img, rng, s); fx.append(f"noise{s}")
    img = jpeg(img, 40); fx.append("jpeg40")
    return img, fx
