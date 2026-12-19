"""Optional high-memory, 24 MP desktop exercise. Linux timing and peak RSS include I/O."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import resource
import tifffile
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from companion.merge import merge, save_result
from companion.examples import make_examples, scene, srgb


def bench(kind):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        make_examples(root / "small")
        frames = []
        pattern = "night" if kind == "correlated" else kind
        if kind == "night":
            rng = np.random.default_rng(333)
            clean = Image.fromarray((srgb(scene()) * 255).astype(np.uint8))
            base = np.asarray(clean.resize((6000, 4000), Image.Resampling.BILINEAR))
        for i, source in enumerate(sorted((root / "small").glob(pattern + "-*.png"))):
            dest = root / (source.stem + ".tif")
            if kind == "night":
                pixels = np.roll(base, (i % 3, -i), axis=(0, 1))
                for row in range(0, 4000, 100):
                    tile = pixels[row : row + 100]
                    tile[:] = np.clip(
                        tile.astype(np.float32) + rng.normal(0, 8, tile.shape), 0, 255
                    )
                if i == 1:
                    pixels[800:1350, 1030:1740] = 225
                tifffile.imwrite(dest, pixels, photometric="rgb")
                del pixels
            else:
                with Image.open(source) as im:
                    enlarged = im.resize((6000, 4000), Image.Resampling.BILINEAR)
                    enlarged.save(dest)
                    enlarged.close()
            frames.append(dest)
        start = perf_counter()
        result = merge(pattern, frames, [-2, 0, 2] if kind == "hdr" else None)
        save_result(result, root / "test.tif")
        print(result.report, flush=True)
        for item in result.report["frames"]:
            i = item["frame"]
            if kind == "night":
                expected, tolerance = (-(i % 3), i), 1
            elif kind == "hdr":
                expected, tolerance = (42 - 42 * i, 42 * i - 42), 3
            elif kind == "focus":
                expected, tolerance = (63, -83), 3
            else:
                if item.get("rejected") != "excess motion":
                    raise ValueError(item)
                continue
            if max(abs(x - y) for x, y in zip(item["shift_yx"], expected)) > tolerance:
                raise ValueError((item, expected))
        if (
            result.report["used"] != (1 if kind == "correlated" else len(frames))
            or result.image.shape != (4000, 6000, 3)
            or not np.isfinite(result.image).all()
        ):
            raise ValueError(result.report)
        print(
            kind,
            result.report["used"],
            "frames",
            round(perf_counter() - start, 2),
            "s",
            round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024),
            "MiB peak",
        )


if __name__ == "__main__":
    bench(sys.argv[1])
