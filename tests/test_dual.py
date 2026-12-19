import tempfile
from pathlib import Path
import unittest
import hashlib

from synthetic import sensor, cr2, colour_chart
from companion.view import render
from companion.dual import (
    pattern,
    neutral_from_gains,
    check_model,
    convert,
    convert_mosaic,
    pair_gain,
    PATTERNS,
    MATRIX,
)
import numpy as np
import rawpy
import tifffile


class DualTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_order_colour_and_level(self):
        rendered = []
        for cfa in PATTERNS:
            dst = self.root / f"{cfa}.DNG"
            data = sensor(cfa=cfa)
            src = data.copy()
            self.assertIn(
                "2.00 EV", convert_mosaic(data, dst, 76, 36, cfa, 2048, 15000)
            )
            np.testing.assert_array_equal(src, data)
            with tifffile.TiffFile(dst) as tf:
                tags = tf.pages[0].tags
                self.assertEqual(tuple(tags[50721].value[::2]), MATRIX)
                self.assertEqual(tags[50778].value, 21)
                self.assertEqual(bytes(tags[33422].value), PATTERNS[cfa])
                self.assertTrue(8100 < tags[50714].value < 8300)
                self.assertTrue(tags[50717].value >= 39000)
                # Input has unequal red, green and blue signals. Check channel order,
                # relative gain and residual field bands, not just metadata.
                arr = tf.asarray().astype(float) - tags[50714].value
                for y in range(4):
                    for x in range(2):
                        ch = cfa[2 * (y % 2) + x]
                        ratio = np.median(
                            arr[80 + y : 400 : 4, 200 + x : 500 : 2]
                            / (arr[80 + y : 400 : 4, 200 + (x ^ 1) : 500 : 2] + 1e-5)
                        )
                        a, b = cfa[2 * (y % 2) : 2 * (y % 2) + 2]
                        rgb = {"R": 0.65, "G": 1, "B": 0.48}
                        self.assertAlmostEqual(
                            ratio, rgb[ch] / rgb[b if not x else a], delta=0.04
                        )
                self.assertLess(
                    abs(
                        np.median(arr[80:400:4, 300:450])
                        - np.median(arr[82:400:4, 300:450])
                    ),
                    45,
                )
            with rawpy.imread(str(dst)) as raw:
                self.assertEqual(pattern(raw), cfa)
                self.assertEqual(raw.raw_image.shape, (478, 692))
                rendered.append(
                    raw.postprocess(use_camera_wb=True, no_auto_bright=True)[
                        60:-60, 60:-60
                    ]
                )
        self.assertLess(np.mean(abs(rendered[0].astype(float) - rendered[1])), 2.0)
        np.testing.assert_allclose(neutral_from_gains([2, 1, 1.5]), [0.5, 1, 2 / 3])

    def test_colour_chart_round_trip(self):
        for cfa in PATTERNS:
            mosaic, expected = colour_chart(cfa)
            dst = self.root / f"chart-{cfa}.dng"
            self.assertIn(
                "2.00 EV", convert_mosaic(mosaic, dst, 76, 36, cfa, 2048, 15000)
            )
            with rawpy.imread(str(dst)) as raw:
                rgb = raw.postprocess(
                    use_camera_wb=True,
                    no_auto_bright=True,
                    output_bps=16,
                    gamma=(1, 1),
                    output_color=rawpy.ColorSpace.sRGB,
                )
            medians = np.array(
                [
                    np.median(rgb[135:305, 45 + 80 * i : 81 + 80 * i], axis=(0, 1))
                    for i in range(len(expected))
                ]
            )
            # Normalize one global brightness scalar using the first grey.
            # Never correct individual channels or fit to the other patches.
            measured = medians * (expected[0, 0] / medians[0].mean())
            error = np.max(abs(measured - expected))
            print(f"{cfa} D65 chart maximum absolute channel error {error:.6f}")
            np.testing.assert_allclose(measured, expected, atol=0.003, rtol=0)

    def test_normal_and_ambiguous_skipped(self):
        dest = self.root / "untouched.DNG"
        for im in (sensor(gain=1), np.full((512, 768), 2048, np.uint16)):
            self.assertIn("skip", convert_mosaic(im, dest, 76, 36, "RGGB", 2048, 15000))
            self.assertFalse(dest.exists())
        self.assertIsNone(pair_gain(np.full((512, 768), 14700), 2048, 15000))
        with self.assertRaises(ValueError):
            convert_mosaic(sensor(), dest, 0, 0, "RGGB", 2048, 15000)
        with self.assertRaises(ValueError):
            convert_mosaic(sensor(), dest, 76, 36, "BGGR", 2048, 15000)
        with self.assertRaises(FileNotFoundError):
            check_model(self.root / "missing.CR2")

    def test_bad_header_and_wrong_model(self):
        src = self.root / "bad.CR2"
        for data in [b"x", cr2(sensor()).replace(b"2000D", b"3000D")]:
            src.write_bytes(data)
            with self.assertRaises(ValueError):
                check_model(src)

    def test_full_cr2_pipeline(self):
        src = self.root / "a ' test.CR2"
        dst = self.root / "out.dng"
        original = sensor(4051, 6096)
        src.write_bytes(cr2(original))
        before = hashlib.sha256(src.read_bytes()).digest()
        with rawpy.imread(str(src)) as r:
            np.testing.assert_array_equal(original, r.raw_image)
            self.assertEqual(pattern(r), "GBRG")
            expected = r.raw_image_visible.size
        del original
        counts = render(src, self.root / "review.png", raw=True)
        self.assertEqual(counts["sites"], expected)
        self.assertEqual(sum(map(sum, counts["bins_rgb"])), expected)
        self.assertTrue((self.root / "review.png").read_bytes().startswith(b"\x89PNG"))
        self.assertIn("GBRG", convert(src, dst))
        self.assertEqual(hashlib.sha256(src.read_bytes()).digest(), before)
        with rawpy.imread(str(dst)) as r:
            self.assertEqual(r.raw_image.shape, (4014, 6020))
            self.assertEqual(pattern(r), "GBRG")
            self.assertGreater(np.std(r.raw_image_visible), 500)
