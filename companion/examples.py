"""Deterministic scene patterns for the offline quick start and regression tests."""

import json
import numpy as np
from scipy import ndimage as nd
from PIL import Image
from .merge import srgb


def scene():
    rng = np.random.default_rng(733)
    y, x = np.indices((192, 288))
    grain = nd.gaussian_filter(rng.random(x.shape), 0.8)
    a = 0.05 + 0.42 * grain + 0.18 * ((x // 12 + y // 11) % 2) + 0.20 * (x / 288)
    return np.stack([a * 0.86, a, a * 0.81], axis=2).astype(np.float32)


def make_examples(dest):
    dest.mkdir(parents=True, exist_ok=False)
    base = scene()
    rng = np.random.default_rng(23)

    def group(kind, frames, ev=None):
        files = []
        for i, frame in enumerate(frames):
            name = f"{kind}-{i}.png"
            Image.fromarray(np.rint(srgb(frame) * 255).astype("uint8")).save(
                dest / name
            )
            files.append(name)
        obj = dict(kind=kind, files=files)
        if ev is not None:
            obj["ev"] = ev
        (dest / (kind + ".json")).write_text(json.dumps(obj, indent=2) + "\n")

    frames = []
    for i in range(6):
        f = base + rng.normal(0, 0.048, base.shape)
        if i == 1:
            f[40:85, 55:109] = 0.96
        frames.append(np.roll(f, (i % 3, -i), axis=(0, 1)))
    group("night", frames)
    blurred = nd.gaussian_filter(base, (2, 2, 0))
    a, b = base.copy(), base.copy()
    a[:, 144:] = blurred[:, 144:]
    b[:, :144] = blurred[:, :144]
    group("focus", [a, np.roll(b, (-3, 4), axis=(0, 1))])
    bright = base.copy()
    bright[:, 190:] *= 2.8
    bright[:, :80] *= 0.12
    levels = [-2, 0, 2]
    frames = [np.roll(bright * 2.0**v, (v, -v), axis=(0, 1)) for v in levels]
    frames[0][50:85, 106:150] = 0.9
    group("hdr", frames, levels)
    return base, bright
