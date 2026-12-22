"""Negative controls with synthetic metadata only."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.check_startup import MACHINE, POOL_LISTS, STAGES, check_milestones, run


class StartupTests(unittest.TestCase):
    def test_reject_inconsistent_epilogue(self):
        regs = {STAGES[0]: "R01=00000000 R02=0000000C",
                STAGES[-2]: "R00=00000000 R01=00000005 R02=FE0D3EFC"}
        record = dict(repeat=1, stop_address=STAGES[-1], stages=[dict(pc=s) for s in STAGES],
                      pool_lists=POOL_LISTS, experimental_flash_id="c22539", sd_only=True,
                      experimental_ram_layout=True, experimental_jp51=True, experimental_display=True,
                      command=["qemu", "-M", MACHINE, "-drive", "/private/sd.img,if=sd,format=raw"])
        check_milestones(record, 1, regs)
        for key, value in (("repeat", True), ("assertion", {}), ("bounded_stop", True),
                           ("sd_only", False), ("experimental_display", False),
                           ("pool_lists", {}), ("stop_address", "0x00003CBC"),
                           ("command", record["command"]+["-drive", "if=ide"]),
                           ("stages", record["stages"][1:])):
            with self.subTest(field=key), self.assertRaises(ValueError):
                check_milestones(dict(record, **{key: value}), 1, regs)
        bad = deepcopy(regs)
        bad[STAGES[0]] = "R01=0000000C R02=0000000C"
        with self.assertRaises(ValueError):
            check_milestones(record, 1, bad)

    def test_missing_archive_creates_nothing(self):
        with TemporaryDirectory() as name:
            root = Path(name)
            with self.assertRaisesRegex(ValueError, "MISSING"):
                run(root, root/"qemu", root/"results")
            self.assertEqual(list(root.iterdir()), [])
