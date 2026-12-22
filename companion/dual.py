"""T7 CR2 -> ML mean23 cr2hdr -> checked, lossless, 16-bit CFA DNG."""

from pathlib import Path
import struct
import subprocess
import sys

import numpy as np
import rawpy
import tifffile

from .files import output

BINARY = Path(__file__).resolve().parents[1] / ("build/cr2hdr.exe" if sys.platform == "win32" else "build/cr2hdr")
MODELS = {"EOS 2000D", "EOS 1500D", "EOS REBEL T7", "EOS KISS X90"}
# LibRaw 0.21.4 EOS 1500D and romangarms patch 0003. XYZ -> camera, D65.
MATRIX = (8300, -2110, -1120, -4917, 12694, 2482, -938, 2141, 5666)
PATTERNS = {"RGGB": bytes([0, 1, 1, 2]), "GBRG": bytes([1, 2, 0, 1])}


def pattern(raw):
    names = raw.color_desc.decode("ascii")
    return "".join(names[raw.raw_color(y, x)] for y in range(2) for x in range(2))


def check_model(path):
    # Read only Make/Model from the little-endian CR2 TIFF directory.
    with open(path, "rb") as f:
        head = f.read(16)
        if head[:4] != b"II*\0" or head[8:12] != b"CR\x02\0":
            raise ValueError("Expected a Canon CR2 header")
        f.seek(struct.unpack_from("<I", head, 4)[0])
        (count,) = struct.unpack("<H", f.read(2))
        if count > 512:
            raise ValueError("Invalid CR2 directory")
        fields = {}
        for key, kind, length, offset in struct.iter_unpack(
            "<HHII", f.read(count * 12)
        ):
            if key in (271, 272) and kind == 2 and 4 < length <= 128:
                f.seek(offset)
                fields[key] = (
                    f.read(length).split(b"\0")[0].decode("ascii").strip().upper()
                )
        model = fields.get(272, "").removeprefix("CANON ")
        if fields.get(271) != "CANON" or model not in MODELS:
            raise ValueError("Only EOS 2000D / 1500D / Rebel T7 / Kiss X90")
        return model


def pair_gain(data, black, white):
    """Reject ordinary, noisy or saturated mosaics before the heavier C reconstruction."""
    medians = []
    for parity in (0, 1):
        n = data.shape[0] // 4 * 4
        a = data[parity:n:4, ::7].astype(np.float32) - black
        b = data[parity + 2 : n : 4, ::7].astype(np.float32) - black
        good = (np.minimum(a, b) > 64) & (np.maximum(a, b) < (white - black) * 0.87)
        if good.sum() < 128:
            return None
        ratio = np.log2(a[good] / b[good])
        ev = float(np.median(ratio))
        if not 0.68 <= abs(ev) <= 4.35 or np.mean(abs(ratio - ev) < 0.38) < 0.60:
            return None
        medians.append(abs(ev))
    return sum(medians) / 2 if abs(medians[0] - medians[1]) < 0.30 else None


def neutral_from_gains(gains):
    if gains is not None:
        rgb = np.asarray(gains[:3], dtype=float)
        if (
            rgb.shape == (3,)
            and np.all(np.isfinite(rgb))
            and np.all((rgb > 0.01) & (rgb < 100))
        ):
            return rgb[1] / rgb
    # D65 fallback when the camera could not estimate WB on interleaved lines.
    neutral = np.asarray(MATRIX).reshape(3, 3) @ [0.95047, 1.0, 1.08883]
    return neutral / neutral[1]


def write_dng(dest, data, cfa, black, white, gains=None, orientation=1):
    if cfa not in PATTERNS or data.ndim != 2 or data.dtype != np.uint16:
        raise ValueError("Invalid output mosaic")
    if not 0 < black < white <= 65535:
        raise ValueError("Invalid DNG levels")
    neutral = neutral_from_gains(gains)
    matrix = tuple(v for n in MATRIX for v in (n, 10000))
    wb = tuple(v for x in neutral for v in (round(float(x) * 100000), 100000))
    tags = [
        (271, "s", 0, "Canon", False),
        (272, "s", 0, "Canon EOS 2000D", False),
        (274, "H", 1, orientation, False),
        (33421, "H", 2, (2, 2), False),
        (33422, "B", 4, PATTERNS[cfa], False),
        (50706, "B", 4, bytes((1, 4, 0, 0)), False),
        (50707, "B", 4, bytes((1, 1, 0, 0)), False),
        (50708, "s", 0, "Canon EOS 2000D", False),
        (50714, "I", 1, black, False),
        (50717, "I", 1, white, False),
        (50721, "2i", 9, matrix, False),
        (50728, "2I", 3, wb, False),
        (50778, "H", 1, 21, False),
    ]
    with output(dest) as temp:
        tifffile.imwrite(
            temp,
            data,
            photometric=32803,
            metadata=None,
            extratags=tags,
            software="t7-stills / cr2hdr",
        )
        with tifffile.TiffFile(temp) as t:
            pg = t.pages[0]
            if (
                pg.shape != data.shape
                or bytes(pg.tags[33422].value) != PATTERNS[cfa]
                or tuple(pg.tags[50721].value) != matrix
                or not np.array_equal(pg.asarray(), data)
            ):
                raise ValueError("DNG verification failed")
        with rawpy.imread(str(temp)) as check:
            if pattern(check) != cfa or check.raw_image.shape != data.shape:
                raise ValueError("DNG decoder CFA/shape mismatch")


def convert_mosaic(data, dest, left, top, cfa, black, white, gains=None, orientation=1):
    if sys.byteorder != "little":
        raise ValueError("cr2hdr currently requires little-endian hosts")
    if data.dtype != np.uint16 or data.ndim != 2 or cfa not in PATTERNS:
        raise ValueError("Expected RGGB or GBRG 14-bit-in-16 input")
    h, w = data.shape
    if not (
        256 <= w <= 6144
        and w % 4 == 0
        and 256 <= h <= 4096
        and 40 <= left <= 128
        and left % 2 == 0
        and 24 <= top <= 96
        and 512 <= black <= 4096
        and 10000 <= white <= 16383
        and data.max() <= 16383
    ):
        raise ValueError("Unsupported geometry, masked borders or levels")
    ev = pair_gain(data[top:, left:], black, white)
    if ev is None:
        return "skip: no reliable alternating exposure"
    if not BINARY.is_file():
        raise FileNotFoundError("Run make build/cr2hdr first")
    header = struct.pack("<7I", w, h, left, top, cfa == "RGGB", black, white)
    r = subprocess.run(
        [BINARY], input=header + data.tobytes(), capture_output=True, timeout=180
    )
    if r.returncode or len(r.stdout) != 8 + data.nbytes:
        error = r.stderr.decode(errors="replace").strip().splitlines()
        raise ValueError(error[-1] if error else f"cr2hdr exited {r.returncode}")
    b, white_out = struct.unpack_from("<II", r.stdout)
    # Crop only even numbers on left. A vertically odd origin flips RGGB/GBRG.
    active = np.frombuffer(r.stdout, "<u2", offset=8).reshape(h, w)[top:, left:]
    if top % 2:
        cfa = cfa[2:] + cfa[:2]
    active = active[: active.shape[0] // 2 * 2, : active.shape[1] // 2 * 2]
    write_dng(dest, active, cfa, b, white_out, gains, orientation)
    return f"{dest} ({ev:.2f} EV, {cfa}, {active.shape[1]}x{active.shape[0]})"


def convert(path, dest):
    check_model(path)
    with rawpy.imread(str(path)) as raw:
        s = raw.sizes
        if (s.raw_width, s.raw_height) != (6096, 4051):
            raise ValueError("Expected full-size T7 CR2")
        return convert_mosaic(
            raw.raw_image,
            dest,
            s.left_margin,
            s.top_margin,
            pattern(raw),
            int(np.median(raw.black_level_per_channel)),
            raw.white_level,
            raw.camera_whitebalance,
            {3: 3, 5: 8, 6: 6}.get(s.flip, 1),
        )
