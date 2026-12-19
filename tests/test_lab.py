from pathlib import Path
import subprocess
import tempfile
import unittest

from PIL import Image
import numpy as np

LAB = Path("build/stilllab").resolve()


class LabTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def lab(self, commands, expected=0):
        r = subprocess.run(
            [LAB],
            cwd=self.root,
            input=commands,
            text=True,
            capture_output=True,
            timeout=5,
        )
        self.assertEqual(r.returncode, expected, r.stdout + r.stderr)
        return r.stdout

    def test_persistence_and_display(self):
        self.lab(
            "set EXPO 1\nset FALSE 1\nset CLIP 1\nset HIST 1\nset PROGRAM 2\nsave\n"
        )
        info = self.lab("show\nlive\nreview\n")
        self.assertIn("100 1/125", info)
        self.assertIn("RAW sites 64000, saturated 2600", info)
        self.assertNotIn("group 1", info)
        with Image.open(self.root / "live.ppm") as im:
            live = np.array(im)
            self.assertEqual(len(np.unique(live[-1], axis=0)), 5)
        with Image.open(self.root / "review.ppm") as im:
            raw = np.array(im)
        self.assertTrue(np.any(live[:10, :66] != raw[:10, :66]))
        self.assertEqual(raw[77, -2].tolist(), [255, 40, 25])
        self.lab("live\n", 1)
        (self.root / "t7still.cfg").write_text("t7.PERIOD = -1\n")
        self.lab("run\n", 2)

    def test_interruption_and_cancellation(self):
        self.assertIn(
            "Interrupted and restored", self.lab("set PROGRAM 4\nrun\ntick 1\n")
        )
        self.assertIn("Cancelled", self.lab("set PROGRAM 1\nrun\ncancel\n"))
        self.assertIn("Lens needs", self.lab("lens 0\nset PROGRAM 4\nrun\n", 1))
        self.lab("set HDR_N 4\n", 1)

    def test_dual_gain_and_hdr_program(self):
        self.assertIn("recovery 800", self.lab("set PROGRAM 7\nrun\n"))
        self.assertIn("recovery 1600", self.lab("set GAIN 4\nset PROGRAM 7\nrun\n"))
        result = self.lab("set PROGRAM 5\nrun\ntick 1000\ntick 1000\n")
        self.assertEqual(result.count("group 1 shot"), 3)
        self.assertIn("offset -1 EV", result)
        self.assertIn("offset +1 EV", result)
        self.assertIn("Restores 1", result)

    def test_full_stack_and_triggers(self):
        stack = self.lab("set STACK_N 2\nset PROGRAM 4\nrun\ntick 1\ntick 300\n")
        self.assertIn("shot 2/2", stack)
        motion = self.lab("set PROGRAM 2\nset COUNT 1\nrun\nscene 90\ntick 100\n")
        self.assertIn("shot 1/1", motion)
        trap = self.lab("set PROGRAM 3\nset COUNT 1\nrun\nfocus 1\ntick 100\n")
        self.assertIn("shot 1/1", trap)
