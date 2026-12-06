"""EYEDENTIFY on-device pre-processing ("camera-fix" layer), applied before the
frame is sent to the vision-language model. It uses only the image itself (no
ground truth): it brightens low light, corrects contrast, reduces sensor noise,
and reverses horizontal walking-motion blur.
(A zoomed LED-display crop was prototyped and dropped: it missed dim displays and
fired on red traffic lights.)

This is the mitigation suggested by the benchmark's findings (reading fails first
under motion blur and low light). Its effect is measured on unseen hard tasks in
docs/FINDINGS.md.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
from skimage import restoration


def _stretch(a):
    lo, hi = np.percentile(a, 1), np.percentile(a, 99)
    a = np.clip((a - lo) / max(hi - lo, 1e-3), 0, 1)
    mean = a.mean()
    gamma = np.log(0.5) / np.log(max(min(mean, 0.95), 0.05))   # bring mean brightness to ~0.5
    return a ** gamma


def _deblur_h(a, length=9, iters=8):
    psf = np.ones((1, length)) / length
    out = np.empty_like(a)
    for c in range(3):
        out[..., c] = restoration.richardson_lucy(a[..., c], psf, num_iter=iters, clip=True)
    return out


def _led_box(a):
    """Bright, saturated orange/amber pixels on a dark background, a typical LED display."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mask = (r > 0.45) & (r - b > 0.22) & (g > 0.2) & (g < r) & (r - g > 0.08)
    mask = ndimage.binary_closing(mask, iterations=3)
    lab, n = ndimage.label(mask)
    if n == 0:
        return None
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    k = int(np.argmax(sizes)) + 1
    if sizes[k - 1] < 80:
        return None
    ys, xs = np.nonzero(lab == k)
    if (xs.max() - xs.min()) < 1.2 * (ys.max() - ys.min()):   # displays are wider than tall
        return None
    pad = 10
    return max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, a.shape[1]), min(ys.max() + pad, a.shape[0])


def enhance(img: Image.Image) -> Image.Image:
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    a = restoration.denoise_tv_chambolle(a, weight=0.08, channel_axis=-1)   # sensor noise
    a = _stretch(a)                                          # low light / glare contrast
    a = _deblur_h(a, iters=3)                                # walking motion blur (mild)
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    out = out.filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2))
    return out
