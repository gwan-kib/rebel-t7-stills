"""Cross-check the old public 1.1.0 summaries. No private input or camera is opened."""

import json
from pathlib import Path
from eos2000d.qemu_workdir import ROM1_110_SHA256
from eos2000d.qemu_smoke import RAM_COPY_110, RAM_COPY_110_SHA256, STARTUP_110_PCS

root = Path(__file__).resolve().parents[1] / "docs" / "2000D-110"
manifest = json.loads((root / "rom-manifest.json").read_text())
historical = json.loads((root / "stub-evidence.json").read_text())
assert manifest["target"]["firmware"] == historical["target"]["firmware"] == "1.1.0"
rom = manifest["images"]["ROM1.BIN"]
assert rom["size_bytes"] == 33554432
assert rom["actual_sha256"] == historical["target"]["rom1_sha256"] == ROM1_110_SHA256
assert manifest["images"]["ROM0.BIN"]["logged_hash_matches"] is False
runtime = historical["qemu_runtime"]
copy = runtime["ram_copy"]
assert copy["sha256"] == RAM_COPY_110_SHA256
for item, key in [
    ("rom_start", "source"),
    ("ram_start", "destination"),
    ("ram_end_exclusive", "end"),
]:
    assert int(copy[item], 16) == RAM_COPY_110[key]
for space in ("rom", "ram"):
    assert (
        int(copy[space + "_end_exclusive"], 16) - int(copy[space + "_start"], 16)
        == copy["size"]
        == 315804
    )
entries = {e["symbol"]: e for e in historical["entries"]}
assert len(STARTUP_110_PCS) == 9
for index, symbol in [
    (0, "firmware_entry"),
    (3, "cstart"),
    (5, "bzero32"),
    (7, "create_init_task"),
    (8, "init_task"),
]:
    assert entries[symbol]["address"] == STARTUP_110_PCS[index]
assert entries["historical_bss_patch_signature"]["status"] == "rejected"
assert entries["RESTARTSTART_ram_reservation"]["status"] == "unresolved"
post = historical["post_startup_observation"]
assert (
    not runtime["full_boot_verified"]
    and not post["gui_startup_verified"]
    and not post["startup_callback_observed"]
)
print("Historical metadata consistent. No ROM read or guest run.")
