"""Run the exact documented companion commands against fresh synthetic data only."""

from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import sys
import os
import shlex
import hashlib
import json
from glob import glob
from PIL import Image
import tifffile
import rawpy

root = Path(__file__).resolve().parents[1]
docs = root / "docs"
env = dict(
    os.environ,
    PYTHONPATH=os.pathsep.join((str(root), os.environ.get("PYTHONPATH", ""))),
)


def digest(p):
    return hashlib.sha256(p.read_bytes()).digest()


def invoke(*words):
    result = run(
        [sys.executable, *words],
        check=True,
        capture_output=True,
        text=True,
        env=env,
        timeout=210,
    )
    return result.stdout


def check():
    invoke("-m", "companion", "examples", "build/samples")
    invoke(str(root / "tests/synthetic.py"), "build/raw")
    originals = {
        p: digest(p) for d in ["raw", "samples"] for p in (Path("build") / d).iterdir()
    }
    commands = {}
    for page in [
        docs / "companion.md",
        docs / "windows.md",
        root / "README.md",
        *sorted((docs / "features").glob("*.md")),
    ]:
        for line in page.read_text().splitlines():
            if line == "python3 -m companion --help":
                assert "preview" in invoke("-m", "companion", "--help")
                continue
            if line.startswith("python3 -m companion ") and not line.startswith(
                "python3 -m companion examples "
            ):
                commands[line] = None
    for line in commands:
        args = shlex.split(line)[1:]
        assert args[:2] == ["-m", "companion"] and "-o" in args
        dest = Path(args[-1])
        assert dest.resolve().is_relative_to(Path("build").resolve())
        expanded = []
        for word in args:
            expanded.extend(sorted(glob(word)) if "*" in word else [word])
        result = invoke(*expanded)
        kind = args[2]
        if kind in ("preview", "review"):
            with Image.open(dest) as im:
                im.verify()
            if kind == "review":
                assert json.loads(result)["sites"] == 24170300
        elif kind == "convert":
            assert "skip:" in result and not (dest / "normal.DNG").exists()
            with rawpy.imread(str(dest / "dual.DNG")) as raw:
                assert raw.raw_image.shape == (4014, 6020)
        elif kind == "group":
            assert len(json.loads(dest.read_text())["files"]) == 3
        else:
            out = list(dest.glob("*.tif")) if kind == "batch" else [dest]
            assert len(out) == (3 if dest.name == "results" else 1)
            for p in out:
                with tifffile.TiffFile(p) as t:
                    info = json.loads(t.pages[0].description)
                    assert info["used"] == dict(focus=2, night=6, hdr=3)[info["kind"]]
    assert all(digest(p) == sha for p, sha in originals.items())
    print(
        f"{len(commands)} companion examples passed, {len(originals)} inputs unchanged"
    )


with TemporaryDirectory() as d:
    os.chdir(d)
    check()
