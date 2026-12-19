import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image
import tifffile

from companion.__main__ import main, load_group
from companion.examples import make_examples
from companion.merge import merge, photo, save_result, srgb
from companion.files import output
from companion.view import render, PALETTE


class MergeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.src = self.root / "input"
        self.base, self.bright = make_examples(self.src)

    def read(self, kind):
        return load_group(self.src / (kind + ".json"))

    def error(self, kind):
        op, paths, ev = self.read(kind)
        result = merge(op, paths, ev)
        roi = np.s_[15:-15, 15:-15]

        def rmse(x):
            return float(np.sqrt(np.mean((x[roi] - self.base[roi]) ** 2)))

        a, b = rmse(photo(paths[0])), rmse(result.image)
        print(f"{op} RMSE {a:.6f} -> {b:.6f}")
        self.assertLess(b, 0.50 * a)
        return result

    def test_noise_motion_and_alignment(self):
        r = self.error("night")
        self.assertEqual(r.report["used"], 6)
        self.assertEqual(r.report["frames"][0]["shift_yx"], [-1, 1])
        self.assertGreater(r.report["frames"][0]["masked_fraction"], 0.045)
        self.assertLess(
            float(abs(r.image[48:78, 68:90] - self.base[48:78, 68:90]).mean()), 0.03
        )

    def test_preview_legend_and_protection(self):
        path = self.read("night")[1][0]
        original = path.read_bytes()
        out = self.root / "preview.png"
        self.assertEqual(
            render(path, out, peak=48, high=245, low=12, crop=1, false=True)["plane"],
            "preview luma",
        )
        with Image.open(out) as f:
            image = np.array(f)
        np.testing.assert_array_equal(image[-1, 20::58], PALETTE[1:6])
        self.assertTrue((image[60, 96] == 255).all())
        with self.assertRaises(FileExistsError):
            render(path, out)
        with self.assertRaises(ValueError):
            render(path, out, low=220, high=150)
        self.assertEqual(path.read_bytes(), original)

    def test_sharp_regions(self):
        r = self.error("focus")
        self.assertEqual(r.report["frames"][0]["shift_yx"], [3, -4])
        for roi in [np.s_[30:-30, 20:120], np.s_[30:-30, 170:260]]:
            self.assertLess(abs(r.image[roi] - self.base[roi]).mean(), 0.012)

    def test_hdr_recovery_and_ghost_mask(self):
        kind, paths, ev = self.read("hdr")
        r = merge(kind, paths, ev)
        self.assertEqual(r.report["used"], 3)
        self.assertGreater(r.report["frames"][0]["masked_fraction"], 0.03)
        self.assertLess(
            abs(r.image[60:75, 118:134] - self.base[60:75, 118:134]).mean(), 0.025
        )
        bright = np.s_[40:-40, 220:250, 1]
        a, b = photo(paths[1])[bright], r.image[bright]
        self.assertGreater(np.std(b), np.std(a))
        self.assertLess((b >= 0.999).mean(), (a >= 0.999).mean())
        for bad in [
            None,
            [0],
            [0, 0, 1],
            [-1, 1, 2],
            [0, np.nan, 2],
            [False, 1, 2],
            [0, 1, 10**400],
        ]:
            with self.assertRaises(ValueError):
                merge(kind, paths, bad)

    def test_reject_unrelated_frame(self):
        _, paths, _ = self.read("night")
        other = self.root / "other.png"
        Image.fromarray(np.full(self.base.shape, 177, np.uint8)).save(other)
        r = merge("night", [paths[0], other])
        self.assertEqual(r.report["decision"], "single frame preferred")
        np.testing.assert_array_equal(photo(paths[0]), r.image)
        with self.assertRaises(ValueError):
            merge("night", [other, other])
        Image.fromarray(np.zeros((32, 48, 3), np.uint8)).save(other)
        with self.assertRaises(ValueError):
            merge("night", [paths[0], other])

    def test_same_luminance_motion(self):
        # A moving red object replaces a green one at equal linear luminance.
        ref = self.base.copy()
        ref[45:110, 90:153] = [0.1, 0.37, 0.08]
        other = ref.copy()
        other[45:110, 90:153] = [0.9, 0.37 - 0.8 * 0.2126 / 0.7152, 0.08]
        roi = np.s_[60:94, 101:142]
        for kind, stops in (("night", None), ("hdr", [0, -1])):
            paths = [self.root / f"{kind}-{i}.tif" for i in range(2)]
            for i, frame in enumerate((ref, other)):
                gain = 2.0 ** stops[i] if stops else 1
                tifffile.imwrite(
                    paths[i], np.rint(srgb(frame * gain) * 65535).astype(np.uint16)
                )
            result = merge(kind, paths, stops)
            self.assertEqual(result.report["used"], 2)
            np.testing.assert_allclose(result.image[roi], ref[roi], atol=0.001)

    def test_hdr_single_channel_clipping(self):
        ref = self.base.copy()
        ref[45:110, 90:153] = [2.0, 0.2, 0.1]
        paths = [self.root / f"red-{i}.tif" for i in range(2)]
        for i, gain in enumerate((1, 0.25)):
            tifffile.imwrite(
                paths[i], np.rint(srgb(ref * gain) * 65535).astype(np.uint16)
            )
        result = merge("hdr", paths, [0, -2])
        # The bright red channel maps to 0.875 at the HDR shoulder. The two
        # other channels must keep their 10:1 and 20:1 ratios to red.
        self.assertEqual(result.report["used"], 2)
        np.testing.assert_allclose(
            result.image[75, 120], [0.875, 0.0875, 0.04375], atol=0.002
        )

    def test_write_groups_and_move_together(self):
        kind, paths, ev = self.read("hdr")
        dest = self.src / "nested" / "set.json"
        args = ["group", kind, *paths, "--ev=-2,0,2", "-o", dest]
        self.assertEqual(main(args), 0)
        self.assertEqual(main(args), 1)
        self.assertEqual(main(["group", "night", paths[0], paths[0], "-o", dest]), 1)
        moved = self.root / "moved"
        self.src.rename(moved)
        group = moved / "nested" / "set.json"
        self.assertEqual(load_group(group)[2], ev)
        self.assertEqual(main(["batch", group, "-o", moved]), 0)
        self.assertTrue((moved / "set.tif").is_file())

    def test_batch_continues_and_preserves_sources(self):
        def hashes():
            return [
                hashlib.sha256(p.read_bytes()).digest()
                for p in sorted(self.src.iterdir())
            ]

        before = hashes()
        dest = self.root / "results"
        groups = sorted(self.src.glob("*.json"))
        self.assertEqual(
            main(["batch", self.root / "missing.json", *groups, "-o", dest]), 1
        )
        for k in ("night", "focus", "hdr"):
            with tifffile.TiffFile(dest / (k + ".tif")) as f:
                self.assertEqual(f.pages[0].dtype, np.uint16)
                self.assertEqual(json.loads(f.pages[0].description)["kind"], k)
        self.assertEqual(hashes(), before)
        self.assertEqual(main(["batch", groups[0], "-o", dest]), 1)
        self.assertEqual(hashes(), before)

    def test_no_partial_output_on_interrupt_full_or_oom(self):
        out = self.root / "out.tif"
        with self.assertRaises(KeyboardInterrupt):
            with output(out) as p:
                p.write_bytes(b"half")
                raise KeyboardInterrupt
        r = merge(*self.read("focus"))
        for error in (OSError(28, "No space"), MemoryError()):
            with patch("companion.merge.tifffile.imwrite", side_effect=error):
                with self.assertRaises(type(error)):
                    save_result(r, out)
            self.assertEqual(list(self.root.iterdir()), [self.src])
        with self.assertRaises(FileExistsError):
            with output(out) as p:
                p.write_bytes(b"job")
                out.write_bytes(b"existing")
        self.assertEqual(out.read_bytes(), b"existing")

    def test_single_commands_and_reopen_tiff(self):
        for kind in ("hdr", "focus", "night"):
            _, paths, _ = self.read(kind)
            dest = self.root / (kind + ".tif")
            args = [kind, *paths, "-o", dest]
            if kind == "hdr":
                args.append("--ev=-2,0,2")
            self.assertEqual(main(args), 0)
            self.assertEqual(photo(dest).shape, self.base.shape)
