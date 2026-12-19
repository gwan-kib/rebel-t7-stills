"""Generated sensor patterns. Does not need or contain a photograph."""

import numpy as np


def sensor(h=514, w=768, cfa="GBRG", gain=4):
    # Compute one block at a time so a T7-sized simulation stays inexpensive.
    data = np.empty((h, w), np.uint16)
    rng = np.random.default_rng(7)
    x = np.arange(w)[None, :]
    for start in range(0, h, 96):
        y = np.arange(start, min(h, start + 96))[:, None]
        shade = 60 + 3800 * (x / w) ** 3 + 200 * np.sin(y / 60) ** 2
        channel = np.array([[0.65, 1], [1, 0.48]])[(y + (cfa == "GBRG")) % 2, x % 2]
        field = shade * channel * np.where(y % 4 < 2, gain, 1)
        scene = np.where((x >= 76) & (y >= 36), field, 0)
        data[start : start + len(y)] = np.clip(
            2048 + scene + rng.normal(0, 6, field.shape), 0, 14800
        )
    return data


def colour_chart(cfa):
    """An eight-patch linear sRGB scene under D65 in a noisy, 2 EV mosaic.

    Simulate camera responses using the pinned LibRaw coefficients, kept
    independent of the writer. This tests the transform in both directions,
    without treating a generated chart as measured sensor calibration.
    """
    rgb = np.array(
        [
            [0.55, 0.55, 0.55],
            [0.70, 0.18, 0.15],
            [0.12, 0.59, 0.17],
            [0.11, 0.17, 0.70],
            [0.45, 0.30, 0.15],
            [0.1, 0.49, 0.53],
            [0.45, 0.16, 0.48],
            [0.27, 0.27, 0.27],
        ]
    )
    xyz = (
        rgb
        @ np.array(
            [
                [0.4124564, 0.3575761, 0.1804375],
                [0.2126729, 0.7151522, 0.072175],
                [0.0193339, 0.119192, 0.9503041],
            ]
        ).T
    )
    camera = (
        xyz
        @ np.array(
            [
                [0.8300, -0.2110, -0.1120],
                [-0.4917, 1.2694, 0.2482],
                [-0.0938, 0.2141, 0.5666],
            ]
        ).T
    )
    data = sensor(cfa=cfa)
    y, x = np.indices(data.shape)
    cells = np.array(["RGB".index(c) for c in cfa])[2 * (y % 2) + x % 2]
    for i, patch in enumerate(camera):
        m = (x >= 100 + i * 80) & (x < 180 + i * 80) & (y >= 120) & (y < 380)
        light = patch[cells[m]] * np.where(y[m] % 4 < 2, 4, 1)
        data[m] = np.rint(
            2048 + 3000 * light + np.random.default_rng(i).normal(0, 5, light.shape)
        )
    return data, rgb


def cr2(data):
    """Minimal CR2 container with a synthetic single-component lossless JPEG.
    FF fill before SOS accommodates LibRaw's non-DNG SOF3 reader.
    """
    import imagecodecs
    import struct as s

    h, w = data.shape
    jpg = imagecodecs.ljpeg_encode(data, bitspersample=14).replace(
        bytes.fromhex("ffda"), bytes.fromhex("ffffda"), 1
    )

    def ifd(items, nxt=0):
        return (
            s.pack("<H", len(items))
            + b"".join(s.pack("<HHII", *e) for e in sorted(items))
            + s.pack("<I", nxt)
        )

    header = b"II*\0" + s.pack("<I", 16) + b"CR\2\0" + s.pack("<I", 512)
    model = b"Canon EOS 2000D\0"
    m = ifd(
        [
            (256, 4, 1, 160),
            (257, 4, 1, 120),
            (258, 3, 1, 8),
            (259, 3, 1, 6),
            (262, 3, 1, 2),
            (271, 2, 6, 256),
            (272, 2, len(model), 266),
            (277, 3, 1, 3),
        ],
        512,
    )
    raw = ifd(
        [
            (256, 4, 1, w),
            (257, 4, 1, h),
            (258, 3, 1, 14),
            (259, 3, 1, 6),
            (262, 3, 1, 32803),
            (273, 4, 1, 1024),
            (277, 3, 1, 1),
            (278, 4, 1, h),
            (279, 4, 1, len(jpg)),
        ]
    )
    return (
        ((header + m).ljust(256, b"\0") + b"Canon\0".ljust(10, b"\0") + model).ljust(
            512, b"\0"
        )
        + raw.ljust(512, b"\0")
        + jpg
    )


if __name__ == "__main__":
    import sys
    from pathlib import Path

    dest = Path(sys.argv[1])
    dest.mkdir(parents=True, exist_ok=False)
    for name, gain in (("dual", 4), ("normal", 1)):
        with (dest / (name + ".CR2")).open("xb") as f:
            f.write(cr2(sensor(4051, 6096, gain=gain)))
