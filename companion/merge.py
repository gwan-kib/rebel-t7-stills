"""Register and fuse groups of still photos. Work in linear RGB, one candidate at a time."""

from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
from scipy import fft, ndimage as nd
from PIL import Image, ImageOps
import rawpy
import tifffile

from .files import output


def linear(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def photo(path):
    suffix = path.suffix.lower()
    if suffix in (".cr2", ".dng"):
        with rawpy.imread(str(path)) as r:
            data = r.postprocess(
                use_camera_wb=True, no_auto_bright=True, output_bps=16, gamma=(1, 1)
            )
            return data.astype(np.float32) / 65535
    if suffix in (".tif", ".tiff"):
        data = tifffile.imread(path)
        if (
            data.ndim != 3
            or data.shape[2] != 3
            or data.dtype not in (np.uint8, np.uint16)
        ):
            raise ValueError("Expected an 8- or 16-bit RGB TIFF")
        return linear(data.astype(np.float32) / np.iinfo(data.dtype).max)
    with Image.open(path) as im:
        return linear(
            np.asarray(ImageOps.exif_transpose(im).convert("RGB"), np.float32) / 255
        )


def luminance(rgb):
    return rgb[:, :, 0] * 0.2126 + rgb[:, :, 1] * 0.7152 + rgb[:, :, 2] * 0.0722


def edges(y, scale):
    h, w = y.shape
    if scale > 1:
        y = (
            y[: h // scale * scale, : w // scale * scale]
            .reshape(h // scale, scale, w // scale, scale)
            .mean((1, 3))
        )
    x = np.log1p(10 * y)
    return nd.gaussian_filter(x, 0.85) - nd.gaussian_filter(x, 3.5)


def overlap(shape, dy, dx):
    # A positive dy moves the candidate down in reference coordinates.
    h, w = shape
    return (
        (slice(max(dy, 0), min(h, h + dy)), slice(max(dx, 0), min(w, w + dx))),
        (slice(max(-dy, 0), min(h, h - dy)), slice(max(-dx, 0), min(w, w - dx))),
    )


def registration(ref, other, offset=0):
    """Propose translations at two spectral weightings and refine accepted peaks."""
    h, w = ref.shape
    # Complementary focus planes may share little fine detail. Score peaks
    # from two resolutions and two degrees of phase whitening on one grid.
    candidates = []
    scales = sorted(
        {
            max(1, min(min(h, w) // 16, (max(h, w) + size - 1) // size))
            for size in (768, 288)
        }
    )
    for scale in scales:
        a, b = edges(ref, scale), edges(other, scale)
        win = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1])).astype(
            np.float32
        )
        spec = fft.rfft2(a * win) * fft.rfft2(b * win).conj()
        magnitude = abs(spec) + 1e-5
        for spectrum in (spec / magnitude, spec / np.sqrt(magnitude)):
            corr = fft.irfft2(spectrum, s=a.shape)
            peak = np.unravel_index(corr.argmax(), corr.shape)
            dy, dx = (
                int((x + n // 2) % n - n // 2) * scale for x, n in zip(peak, a.shape)
            )
            if (
                abs(dy) <= h * 0.15
                and abs(dx) <= w * 0.15
                and (dy, dx, scale) not in candidates
            ):
                candidates.append((dy, dx, scale))
    if not candidates:
        return dy, dx, -1.0
    py = max(abs(c[0]) for c in candidates) + scale + 2
    px = max(abs(c[1]) for c in candidates) + scale + 2
    if h <= 2 * py or w <= 2 * px:
        return dy, dx, -1.0
    ys = np.arange(py, h - py, max(1, h // 200))
    xs = np.arange(px, w - px, max(1, w // 220))
    # Clip both to the range observable by *both* exposures. Otherwise broad
    # saturated edges can pull a correct peak towards the brighter area.
    factor = 2.0**offset
    common = min(factor, 1.0)
    u = np.sqrt(np.minimum(common, factor * ref[np.ix_(ys, xs)]))
    u -= u.mean()
    norm = np.sqrt((u * u).sum())
    if norm < 1e-6:
        return 0, 0, -1.0

    def score(y, x):
        v = np.sqrt(np.minimum(common, other[np.ix_(ys - y, xs - x)]))
        v -= v.mean()
        return float((u * v).sum() / (norm * np.sqrt((v * v).sum()) + 1e-9))

    best = score(0, 0), 0, 0
    scores = {(0, 0): best[0]}
    for dy, dx, scale in candidates:
        stride = max(1, scale // 3)
        for step, radius in ((stride, scale), (1, stride)):
            local = -2.0, dy, dx
            for y in range(dy - radius, dy + radius + 1, step):
                for x in range(dx - radius, dx + radius + 1, step):
                    if (
                        abs(y) > h * 0.15
                        or abs(x) > w * 0.15
                        or abs(y) >= py
                        or abs(x) >= px
                    ):
                        continue
                    if (y, x) not in scores:
                        scores[y, x] = score(y, x)
                    if scores[y, x] > local[0]:
                        local = scores[y, x], y, x
            if local[0] > best[0]:
                best = local
            _, dy, dx = local
            if stride == 1:
                break
    return best[1], best[2], best[0]


def sharpness(y):
    return nd.gaussian_filter(abs(nd.laplace(nd.gaussian_filter(y, 0.65))), 1.6)


def weight(level, kind):
    if kind == "hdr":
        # Down-weight shadows and saturation, keep a finite reference at extremes.
        return np.clip((level - 0.005) / 0.18, 0, 1) * np.clip(
            (0.995 - level) / 0.20, 0, 1
        )
    if kind == "focus":
        return (sharpness(level) + 0.0003) ** 3
    return np.ones_like(level)


def moving_pixels(kind, original, candidate, ref_rgb, src_rgb, scale):
    """Compare exposure-matched luminance and colour without blurring saved pixels."""
    expected = np.clip(original / scale, 0.0, 1.0)
    diff = abs(nd.gaussian_filter(candidate - expected, 1.25))
    if kind == "night":
        mask = diff > np.maximum(0.033, original * 0.10)
    else:
        # A clipped red channel, for example, can hide under midtone luma.
        # In that case compare only the remaining measurable channels.
        measurable = (original > 0.012) & (np.max(ref_rgb, axis=2) < 0.965)
        mask = (diff > 0.055 + 0.12 * expected) & measurable
    # Equal-luminance objects can still differ in colour. Use a higher
    # threshold for individual, noisier channels. Process one at a time.
    for ch in range(3):
        ref = ref_rgb[..., ch]
        estimated = np.clip(ref / scale, 0.0, 1.0)
        delta = src_rgb[..., ch] - estimated
        if kind == "hdr":
            delta[(ref < 0.012) | (ref >= 0.965)] = 0
        change = abs(nd.gaussian_filter(delta, 1.25))
        mask |= change > (0.095 + 0.18 * estimated)
    return nd.maximum_filter(mask, size=5)


@dataclass
class Result:
    image: np.ndarray
    report: dict


def validate_group(kind, paths, ev=None):
    """Exposure offsets are in stops relative to the nominal 0 EV frame."""
    if kind not in ("night", "focus", "hdr") or not 2 <= len(paths) <= 40:
        raise ValueError("Expected 2 to 40 photos and night, focus or hdr")
    files = [Path(p).resolve(strict=True) for p in paths]
    if not all(f.is_file() for f in files):
        raise ValueError("Group requires regular files")
    if len({(p.stat().st_dev, p.stat().st_ino) for p in files}) != len(files):
        raise ValueError("Duplicate frame")
    if kind == "hdr":
        if (
            ev is None
            or len(ev) != len(files)
            or not all(type(x) in (int, float) and -6 <= x <= 6 for x in ev)
            or len(set(ev)) != len(files)
            or 0 not in ev
        ):
            raise ValueError("Supply unique EVs in [-6,6], one per file including 0")
        ref_index = ev.index(0)
    else:
        if ev is not None:
            raise ValueError("EVs only apply to HDR")
        ev = [0] * len(files)
        ref_index = 0
    return files, ev, ref_index


def merge(kind, paths, ev=None):
    files, ev, ref_index = validate_group(kind, paths, ev)
    ref = photo(files[ref_index])
    h, w = ref.shape[:2]
    if min(h, w) < 32 or max(h, w) > 8192 or w * h > 32_000_000:
        raise ValueError("Expected 32 px minimum and at most 32 MP / 8192 px per side")
    base = luminance(ref)
    weights = np.maximum(weight(base, kind), 1e-11 if kind == "focus" else 0.001)
    if kind == "hdr":
        # Leave only a fallback contribution when any reference channel clips.
        weights[np.max(ref, axis=2) >= 0.995] = 0.001
    combined = ref * weights[..., None]
    used = 1
    audit = []
    for i, path in enumerate(files):
        if i == ref_index:
            continue
        image = photo(path)
        if image.shape != ref.shape:
            raise ValueError("Different image sizes or orientation")
        y = luminance(image)
        dy, dx, quality = registration(base, y, ev[i])
        item = dict(frame=i, shift_yx=[dy, dx], correlation=round(quality, 4))
        audit.append(item)
        if quality < (0.30 if kind == "focus" else 0.48):
            item["rejected"] = "unreliable alignment"
            continue
        target, source = overlap((h, w), dy, dx)
        signal = y[source]
        src = image[source]
        original = base[target]
        wgt = weight(signal, kind)
        scale = 2.0 ** (-ev[i])
        if kind in ("hdr", "night"):
            mask = moving_pixels(kind, original, signal, ref[target], src, scale)
            if kind == "hdr":
                wgt[np.max(src, axis=2) >= 0.995] = 0
            moved = float(mask.mean())
            item["masked_fraction"] = round(moved, 5)
            if moved > (0.25 if kind == "night" else 0.50):
                item["rejected"] = "excess motion"
                continue
            wgt[mask] = 0
        if not np.any(wgt):
            item["rejected"] = "no usable pixels"
            continue
        combined[target] += src * (wgt * scale)[..., None]
        weights[target] += wgt
        used += 1
    combined /= weights[..., None]
    if used == 1:
        combined = ref
    elif kind == "hdr":
        # Smooth highlight rolloff above 0.5 with a continuous slope at the knee.
        peak = combined.max(axis=2)
        t = np.maximum(peak - 0.5, 0)
        mapped = 0.5 + t / (1 + 2 * t)
        combined *= np.minimum(mapped / np.maximum(peak, 1e-6), 1.0)[..., None]
    return Result(
        combined,
        dict(
            kind=kind,
            reference=ref_index,
            used=used,
            decision="single frame preferred" if used == 1 else "merged",
            frames=audit,
        ),
    )


def save_result(result, dest):
    """Store the report in ImageDescription so one atomic publication is enough."""
    with output(dest) as tmp:
        data = np.rint(srgb(result.image) * 65535).astype(np.uint16)
        tifffile.imwrite(
            tmp,
            data,
            photometric="rgb",
            metadata=None,
            description=json.dumps(result.report),
        )
        with tifffile.TiffFile(tmp) as tf:
            if (
                tf.pages[0].shape != data.shape
                or tf.pages[0].dtype != np.uint16
                or (json.loads(tf.pages[0].description) != result.report)
                or not np.array_equal(tf.pages[0].asarray(), data)
            ):
                raise ValueError("Invalid result TIFF")
