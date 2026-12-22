"""Run a paired, private Canon-only QEMU check. No ML or hardware payload."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from .eos2000d.qemu_reset_report import (
    POOL_LISTS, check_mmio_coverage, check_stops, check_wire, parse_mmio, require,
)
from .eos2000d.qemu_workdir import prepare, validate_roms

# Ordered debugger stops from the private 1.1.0 observations in docs/emulation.md.
STAGES = ("0xFE2AA948", "0xFE2AA98C", "0xFE0CC4E8", "0xFE27D9B8", "0xFE0D3D84", "0xFE0D3D98")
MACHINE = "2000D,firmware=110;reset-window=rom1;flash-id=c22539;ram-layout=512m;jp51=init;display=control"


def check_milestones(result, repeat, registers):
    require(type(result["repeat"]) is int and result["repeat"] == repeat, "wrong repetition")
    require(result.get("stop_address") == STAGES[-1] and not result.get("bounded_stop")
            and "assertion" not in result, "missing Startup epilogue")
    require([s["pc"] for s in result["stages"]][-len(STAGES):] == list(STAGES),
            "missing or reordered display, GUI, playback or exit stages")
    require("R01=00000000" in registers[STAGES[0]] and "R02=0000000C" in registers[STAGES[0]],
            "display poll did not clear")
    require("R00=00000000 R01=00000005 R02=FE0D3EFC" in registers[STAGES[-2]],
            "unexpected final debug call")
    require(result.get("pool_lists") == POOL_LISTS, "resource pool mismatch")
    require(all(result.get(k) is True for k in
                ("sd_only", "experimental_ram_layout", "experimental_jp51", "experimental_display"))
            and result.get("experimental_flash_id") == "c22539", "wrong experiment")
    argv = result["command"]
    require(isinstance(argv, list) and argv.count("-M") == 1 and
            argv[argv.index("-M")+1] == MACHINE and argv.count("-drive") == 1 and
            argv[argv.index("-drive")+1].endswith("/sd.img,if=sd,format=raw"),
            "unexpected emulated machine or storage")


def verify(root):
    stamps = set()
    for index in (1, 2):
        folder = root / f"reset-window-{index}"
        result = json.loads((folder/"result.json").read_text())
        check_milestones(result, index, check_stops(result))
        log = (folder/"output.log").read_text(errors="replace")
        trace = [json.loads(line) for line in (folder/"flashif.jsonl").read_text().splitlines()]
        require(trace and len(trace) == result["flashif_events"] and
                all(e["step"] == i for i, e in enumerate(trace, 1)), "partial FlashIF trace")
        require(check_mmio_coverage(trace, log) == result["flashif_mmio_coverage"] == 377,
                "unexpected FlashIF transfers")
        check_wire(parse_mmio(log))
        stamp = trace[0]["time_monotonic_ns"]
        require(type(stamp) is int and stamp > 0 and stamp not in stamps, "duplicate capture")
        stamps.add(stamp)


def run(root, binary, output):
    errors = validate_roms(root, "110")
    require(not errors, ", ".join(errors))
    require(binary.is_file() and os.access(binary, os.X_OK), "a rebuilt QEMU binary is required")
    require(not output.is_relative_to(Path(__file__).resolve().parents[1]),
            "keep private reports outside the checkout")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    # QEMU receives a new, sparse image. Ignore any disks in the archive.
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp)
        prepare(work, True, True, "110", sd_only=True)
        rom = Path("2000D/110/ROM1.BIN")
        (work/rom).symlink_to((root/rom).resolve(strict=True))
        command = [
            sys.executable, "-m", "tools.eos2000d.qemu_probe", str(work),
            "--binary", str(binary), "--log-dir", str(output), "--sd-only",
            "--reset-window", "--flashif-trace", "--flash-id", "c22539", "--ram-layout",
            "--jp51-init", "--display-control", "--watch-at", STAGES[2],
            "--watch-at", STAGES[3], "--watch-at", STAGES[4], "--stop-at", STAGES[5],
            "--repeat", "2", "--timeout", "45",
        ]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
    verify(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="private workdir containing 2000D/110/ROM1.BIN")
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new private directory outside Git")
    args = parser.parse_args()
    try:
        run(args.root.resolve(), args.binary.resolve(), args.output.resolve())
    except (ValueError, OSError, KeyError, IndexError, TypeError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
    print("PASS (2/2)  Experimental Canon startup reached GUI and playback entry, then Startup epilogue.")
    print("No ML code, visible UI, image capture or physical behavior verified.")


if __name__ == "__main__":
    main()
