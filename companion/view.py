"""Run the camera-independent overlay engine on a desktop copy."""

import struct
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps
import rawpy

from .files import output
from .dual import check_model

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


def visible_sites(raw):
    """Keep both green thresholds and the phase at the visible origin."""
    if raw.raw_pattern is None or raw.raw_pattern.shape != (2, 2):
        raise ValueError("Expected a Bayer sensor")
    codes = raw.raw_colors_visible[:2, :2].copy()
    if codes.shape != (2, 2):
        raise ValueError("Missing visible CFA")
    names = raw.color_desc.decode("ascii")
    pattern = "".join(names[i] for i in codes.flat)
    if pattern not in {"RGGB", "GBRG", "GRBG", "BGGR"}:
        raise ValueError("Invalid visible CFA")
    black = [int(raw.black_level_per_channel[i]) for i in codes.flat]
    levels = raw.camera_white_level_per_channel
    white = [int((levels[i] if levels is not None else 0) or raw.white_level)
             for i in codes.flat]
    if not all(0 <= lo < hi <= 65535 for lo, hi in zip(black, white)):
        raise ValueError("Invalid RAW levels")
    return pattern, black, white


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
    mode, extra = int(raw), b""
    if raw:
        check_model(path)
        with rawpy.imread(str(path)) as r:
            pixels = r.raw_image_visible.copy()
            pattern, lows, highs = visible_sites(r)
            cfa = bytes("RGB".index(ch) for ch in pattern)
            black, white = lows[0], highs[0]
            if len(set(lows)) > 1 or len(set(highs)) > 1:
                mode = 2
                extra = struct.pack("<8I", *lows, *highs)
            sizes = r.sizes
            active = [sizes.left_margin, sizes.top_margin, sizes.width, sizes.height]
            # A neutral grayscale backing keeps the raw clipping map in sensor coordinates.
            reduced = pixels[: pixels.shape[0] // 2 * 2, : pixels.shape[1] // 2 * 2]
            signal = np.zeros((reduced.shape[0] // 2, reduced.shape[1] // 2), np.float32)
            for i, (lo, hi) in enumerate(zip(lows, highs)):
                plane = reduced[i // 2 :: 2, i % 2 :: 2].astype(np.float32)
                signal += (plane - lo) / (hi - lo)
            gray = np.sqrt(np.clip(signal / 4, 0, 1))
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
        "<12I", mode, w, h, cw, ch, black, white, peak, high, low, false, crop
    )
    exe = Path(__file__).resolve().parents[1] / ("build/render.exe" if sys.platform == "win32" else "build/render")
    job = subprocess.run(
        [exe], input=args + cfa + extra + pixels.tobytes(), capture_output=True, timeout=30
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
            black=black if len(set(lows)) == 1 else None,
            white=white if len(set(highs)) == 1 else None,
            black_sites=lows, white_sites=highs, visible_cfa=pattern, active_xywh=active,
            under_rgb=counts[-7:-4].tolist(),
            over_rgb=counts[-4:-1].tolist(),
            bins_rgb=counts[:192].reshape(3, 64).tolist(),
        )
    return dict(width=cw, height=ch, plane="preview luma")
