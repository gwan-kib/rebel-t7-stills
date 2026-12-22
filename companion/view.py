"""Run the camera-independent overlay engine on a desktop copy."""

import struct
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
import rawpy

from .files import output
from .dual import PATTERNS, check_model

PALETTE = np.array(
    [
        [0, 0, 0],
        [25, 95, 255],
        [30, 220, 235],
        [120, 120, 120],
        [255, 210, 0],
        [255, 40, 25],
        [20, 255, 75],
        [255, 255, 255],
        [0, 0, 0],
    ],
    np.uint8,
)


def render(path, dest, raw=False, peak=0, high=0, low=0, false=False, crop=0):
    if dest.suffix.lower() != ".png" or sys.byteorder != "little":
        raise ValueError("Use a new PNG on a little-endian host")
    if not (
        0 <= peak <= 96
        and peak % 4 == 0
        and 0 <= high <= 255
        and 0 <= low <= 254
        and 0 <= crop <= 3
    ):
        raise ValueError("View control outside its range")
    if raw:
        check_model(path)
        with rawpy.imread(str(path)) as r:
            pixels = r.raw_image_visible.copy()
            black = int(np.median(r.black_level_per_channel))
            white = r.white_level
            codes = r.raw_colors_visible[:2, :2]
            cfa = PATTERNS["".join(chr(r.color_desc[n]) for n in codes.flat)]
            # A neutral grayscale backing keeps the raw clipping map in sensor coordinates.
            if white <= black:
                raise ValueError("Invalid RAW levels")
            reduced = pixels[: pixels.shape[0] // 2 * 2, : pixels.shape[1] // 2 * 2]
            signal = reduced.reshape(
                reduced.shape[0] // 2, 2, reduced.shape[1] // 2, 2
            ).mean((1, 3), dtype=np.float32)
            gray = np.sqrt(np.clip((signal - black) / (white - black), 0, 1))
            base = Image.fromarray((255 * gray).astype(np.uint8))
            base.thumbnail((960, 640))
            base = base.convert("RGB")
    else:
        with Image.open(path) as f:
            base = ImageOps.exif_transpose(f).convert("RGB")
        base.thumbnail((960, 640))
        pixels = np.asarray(base.convert("L"))
        cfa = bytes(4)
        black, white = 0, 255
    h, w = pixels.shape
    cw, ch = base.size
    if cw < 160 or ch < 48:
        raise ValueError("Image too small for the display legend")
    args = struct.pack(
        "<12I", raw, w, h, cw, ch, black, white, peak, high, low, false, crop
    )
    exe = Path(__file__).resolve().parents[1] / ("build/render.exe" if sys.platform == "win32" else "build/render")
    job = subprocess.run(
        [exe], input=args + cfa + pixels.tobytes(), capture_output=True, timeout=30
    )
    if job.returncode or len(job.stdout) != cw * ch + (199 * 4 if raw else 0):
        raise ValueError(job.stderr.decode().strip() or "Invalid overlay geometry")
    layer = np.frombuffer(job.stdout[: cw * ch], np.uint8).reshape(ch, cw)
    display = np.array(base)
    display[layer != 0] = PALETTE[layer[layer != 0]]
    with output(dest) as tmp:
        Image.fromarray(display).save(tmp)
    if raw:
        counts = np.frombuffer(job.stdout[cw * ch :], "<u4")
        return dict(
            sites=int(counts[-1]),
            black=black,
            white=white,
            under_rgb=counts[-7:-4].tolist(),
            over_rgb=counts[-4:-1].tolist(),
            bins_rgb=counts[:192].reshape(3, 64).tolist(),
        )
    return dict(width=cw, height=ch, plane="preview luma")
