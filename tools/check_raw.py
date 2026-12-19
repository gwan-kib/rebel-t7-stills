"""Exercise the instrumented ML converter. C runs in a separate process per case."""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from companion import dual

sys.path.insert(0, "tests")
from synthetic import sensor

dual.BINARY = Path("build/checked-raw").resolve()
with TemporaryDirectory() as root:
    for i, (cfa, gain) in enumerate(
        [("RGGB", 2), ("GBRG", 4), ("GBRG", 8), ("RGGB", 16)]
    ):
        pixels = sensor(518, 768, cfa, gain)
        dest = Path(root) / f"case{i}.dng"
        result = dual.convert_mosaic(pixels, dest, 76, 36, cfa, 2048, 15000)
        if not dest.is_file():
            raise ValueError(result)
        print("ASan/UBSan", result)
