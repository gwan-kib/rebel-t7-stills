"""Local processing. Every input is read-only and each destination must be new."""

import argparse
import os
import json
from pathlib import Path
import sys

from .dual import convert
from .view import render
from .examples import make_examples
from .merge import merge, save_result, validate_group
from .files import output


def load_group(path):
    doc = json.loads(path.read_text())
    if not isinstance(doc, dict) or not isinstance(doc.get("files"), list):
        raise ValueError("Expected a JSON group with files")
    return doc["kind"], [path.parent / name for name in doc["files"]], doc.get("ev")


def save_group(dest, kind, paths, ev):
    if dest.suffix.lower() != ".json":
        raise ValueError("Use a new .json group")
    files, stops, _ = validate_group(kind, paths, ev)
    names = [os.path.relpath(f, dest.parent.resolve()) for f in files]
    group = dict(kind=kind, files=names)
    if kind == "hdr":
        group["ev"] = stops
    with output(dest) as tmp:
        tmp.write_text(json.dumps(group, indent=2) + "\n")
        if json.loads(tmp.read_text()) != group:
            raise ValueError("Group write failed")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(required=True, dest="cmd")
    ex = commands.add_parser("examples", help="create three synthetic input groups")
    ex.add_argument("dir", type=Path)
    group = commands.add_parser(
        "group", help="save an ordered batch manifest without moving photos"
    )
    group.add_argument("kind", choices=["hdr", "focus", "night"])
    group.add_argument("files", nargs="+", type=Path)
    group.add_argument("-o", "--out", type=Path, required=True)
    group.add_argument("--ev", help="ordered EV values, HDR only")
    for cmd in ("preview", "review"):
        x = commands.add_parser(cmd)
        x.add_argument("photo", type=Path)
        x.add_argument("-o", "--out", type=Path, required=True)
        if cmd == "preview":
            for opt in ("peak", "high", "low", "crop"):
                x.add_argument("--" + opt, type=int, default=0)
            x.add_argument("--false", action="store_true")
    for cmd in ("convert", "batch", "night", "hdr", "focus"):
        x = commands.add_parser(cmd)
        x.add_argument(
            "files", type=Path, nargs="+", help="CR2 files, group JSONs or photos"
        )
        x.add_argument(
            "-o",
            "--out",
            required=True,
            type=Path,
            help="new file for one merge, directory for convert or batch",
        )
        if cmd == "hdr":
            x.add_argument(
                "--ev",
                required=True,
                help="ordered stops including 0, e.g. --ev=-2,0,2",
            )
    args = p.parse_args(None if argv is None else list(map(str, argv)))
    if args.cmd == "examples":
        try:
            make_examples(args.dir)
            print(f"Created groups in {args.dir}")
            return 0
        except OSError as e:
            print(e, file=sys.stderr)
            return 1
    if args.cmd in ("preview", "review"):
        try:
            opts = {
                k: getattr(args, k, 0) for k in ("peak", "high", "low", "false", "crop")
            }
            print(
                json.dumps(render(args.photo, args.out, args.cmd == "review", **opts))
            )
            return 0
        except Exception as e:
            print(e, file=sys.stderr)
            return 1
    failed = 0
    jobs = args.files if args.cmd in ("convert", "batch") else [None]
    for path in jobs:
        try:
            if args.cmd == "convert":
                print(f"{path.name}: {convert(path,args.out/(path.stem+'.DNG'))}")
                continue
            if args.cmd == "batch":
                kind, paths, ev = load_group(path)
                dest = args.out / (path.stem + ".tif")
            else:
                kind, paths, dest = args.cmd, args.files, args.out
                ev = (
                    [float(x) for x in args.ev.split(",")]
                    if getattr(args, "ev", None) is not None
                    else None
                )
            if args.cmd == "group":
                save_group(dest, args.kind, paths, ev)
                print(f"Grouped {len(paths)} files in {dest}")
                continue
            if dest.suffix.lower() not in (".tif", ".tiff"):
                raise ValueError("Choose a new .tif or .tiff output")
            result = merge(kind, paths, ev)
            save_result(result, dest)
            print(f"{dest}: {json.dumps(result.report)}")
        except Exception as exc:
            failed += 1
            print(f"{path or args.cmd}: {type(exc).__name__}: {exc}", file=sys.stderr)
    return int(failed != 0)


if __name__ == "__main__":
    raise SystemExit(main())
