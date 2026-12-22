"""Cross-check the compiled renderer against an independent decoder calculation."""
import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, mock

import numpy as np
import rawpy
from PIL import Image

from companion.view import render, visible_sites
from synthetic import sensor, cr2


def collector():
    root = Path(__file__).resolve().parents[1] / "tools" / "T7-Diagnostics" / "src"
    spec = importlib.util.spec_from_file_location("collector_photos", root / "photos.py")
    photos = importlib.util.module_from_spec(spec)
    with mock.patch.object(sys, "path", [str(root)] + sys.path):
        spec.loader.exec_module(photos)
    return photos


class PhotoEvidence(TestCase):
    def test_per_site_levels_and_shifted_phase(self):
        # Visible origin differs from the file origin. Both green sites
        # have different black and white levels.
        with TemporaryDirectory() as tmp:
            f = Path(tmp)/"test.CR2"
            f.write_bytes(cr2(sensor()))
            rgb = np.array([[2, 3], [1, 0]], np.uint8)
            pixels = np.tile(np.array([[800, 110], [110, 900]], np.uint16), (161, 201))
            raw = SimpleNamespace(
                raw_image_visible=pixels, raw_colors_visible=rgb, color_desc=b"RGBG",
                raw_pattern=np.array([[0, 1], [3, 2]]),
                black_level_per_channel=[10, 100, 20, 120], white_level=900,
                camera_white_level_per_channel=[0, 880, 800, 775],
                sizes=SimpleNamespace(left_margin=1,top_margin=1,width=402,height=322))
            with mock.patch("rawpy.imread") as decoder:
                decoder.return_value.__enter__.return_value = raw
                report = render(f, Path(tmp)/"test.png", raw=True)
            self.assertEqual(report["visible_cfa"], "BGGR")
            self.assertEqual(report["black_sites"], [20,120,100,10])
            self.assertEqual(report["white_sites"], [800,775,880,900])
            self.assertEqual(report["under_rgb"], [0,161*201,0])
            self.assertEqual(report["over_rgb"], [161*201,0,161*201])
            self.assertIsNone(report["black"])
            raw.black_level_per_channel[2] = 800
            with self.assertRaises(ValueError):
                visible_sites(raw)
            raw.raw_pattern = None
            with self.assertRaises(ValueError):
                visible_sites(raw)

    def test_stills_and_collector_counts(self):
        with TemporaryDirectory() as tmp:
            f = Path(tmp)/"test.CR2"
            f.write_bytes(cr2(sensor(4051,6096)))
            decoded = collector().raw(f)
            report = render(f, Path(tmp)/"preview.png", raw=True)
            self.assertEqual(decoded["active_xywh"], report["active_xywh"])
            self.assertEqual(decoded["raw_size"], [6096,4051])
            self.assertEqual(report["sites"], sum(r["pixels"] for r in decoded["counts"]))
            with rawpy.imread(str(f)) as raw:
                phase = raw.raw_colors_visible[:2,:2].copy()
            self.assertEqual(decoded["pattern"], phase.tolist())
            for src, key in [("at_black","under_rgb"),("at_white","over_rgb")]:
                totals = [0,0,0]
                for row in decoded["counts"]:
                    totals["RGB".index(decoded["channels"][row["channel"]])] += row[src]
                self.assertEqual(report[key], totals)

    def test_jpeg_aspect_and_overlay(self):
        with TemporaryDirectory() as tmp:
            f = Path(tmp)/"image.jpg"
            for h in (2656,2240):
                # Only the geometry is taken from the USB observations.
                Image.new("RGB",(3984,h),"#aaaaaa").save(f)
                data = collector().analyze(f,"ISO progression")
                self.assertEqual(data["dimensions"], [3984,h])
                self.assertNotIn("raw",data)
                info = render(f,Path(tmp)/f"guide-{h}.png",crop=1)
                self.assertEqual((info["width"],info["height"]), (960,round(960*h/3984)))
