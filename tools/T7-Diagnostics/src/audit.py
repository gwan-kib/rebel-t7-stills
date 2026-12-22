"""Validate T7 Diagnostics ZIPs offline. Never extract, invoke drivers or grant controls."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
from camera import alias, firmware, settings
from findings import geometry, iso_series, positive

MEMBERS = frozenset("""
summary.json summary.html device/identification.json device/usb_properties.json
device/capabilities.json settings/camera_properties.json settings/supported_values.json
liveview/frame_metadata.json liveview/performance.csv photography/image_metadata.json
photography/raw_analysis.json photography/exposure_tests.csv performance/timing_results.csv
evidence/hardware_evidence.json performance/observations.json logs/application.log
evidence/remaining_blockers.md evidence/public_research.md
""".split())
SUMS = "SHA256SUMS.txt"
LIMIT = 16 * 1024 * 1024
USB_ORIGINS = {"selected USB still", "approved USB still"}


def require(test):
    if not test:
        raise ValueError("Inconsistent or unsupported diagnostic archive")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs))
    return obj


def decode(data):
    return json.loads(data, object_pairs_hook=unique, parse_constant=lambda _: require(False))


def read_archive(path):
    require(path.is_file() and path.stat().st_size <= 4 * LIMIT)
    with zipfile.ZipFile(path) as z:
        items = z.infolist()
        require(len(items) == len(MEMBERS)+1 and set(z.namelist()) == MEMBERS | {SUMS})
        require(sum(i.file_size for i in items) <= 4 * LIMIT and
                all(i.file_size <= LIMIT and i.orig_filename == i.filename for i in items))
        manifest = {}
        for line in z.read(SUMS).decode("ascii").splitlines():
            digest, sep, name = line.partition("  ")
            require(sep and re.fullmatch("[0-9a-f]{64}", digest) and name not in manifest)
            manifest[name] = digest
        require(set(manifest) == MEMBERS)
        records = {}
        for name in MEMBERS:
            payload = z.read(name)
            require(hashlib.sha256(payload).hexdigest() == manifest[name])
            if name.endswith(".json"):
                records[name] = decode(payload)
    s = records["summary.json"]
    device = records["device/identification.json"]
    props = records["settings/camera_properties.json"]
    stills = records["photography/image_metadata.json"]
    raw = records["photography/raw_analysis.json"]
    require(type(s["schema"]) is int and s["schema"] in (1, 2))
    require(s["mode"] in ("USB", "LOCAL", "SIMULATION") and s["device"] == device and
            records["evidence/hardware_evidence.json"]["mode"] == s["mode"])
    require(isinstance(s["started"], str) and s["started"] and
            all(isinstance(v, list) for v in (stills, props, raw)))
    for key, value in (("samples", len(stills)), ("properties", len(props)),
                       ("available", sum(p["raw"] is not None for p in props))):
        require(type(s[key]) is int and s[key] == value)
    for p in props:
        require(p["status"] == ("available" if p["raw"] is not None else "unavailable"))
    shooting = len(settings(dict(properties=props)))
    if s["schema"] == 2:
        require(s["collector_version"] in ("2.0", "2.1") and
                type(s["shooting_setting_readings"]) is int and s["shooting_setting_readings"] == shooting)
    if s["mode"] == "USB":
        versions = {p["raw"] for p in props if p["name"] == "Firmware" and p["raw"] is not None}
        require(all(firmware(v) == v and v for v in versions))
        expected = next(iter(versions)) if len(versions) == 1 else None
        require(device.get("firmware") == expected)
        if device.get("compatibility") == "match":
            require(expected == "1.1.0" and alias(device.get("model")))
    for n, sample in enumerate(stills, 1):
        require(isinstance(sample, dict) and "_batch" not in sample and "raw" not in sample)
        require(isinstance(sample.get("canon", {}), dict) and isinstance(sample.get("exif", {}), dict))
        if "dimensions" in sample:
            dims = sample["dimensions"]
            require(isinstance(dims, list) and len(dims) == 2 and
                    all(type(v) is int and 1 <= v <= 65535 for v in dims))
        if s.get("collector_version") == "2.1":
            selection = sample["selection"]
            require(type(selection) is int and 1 <= selection <= n)
            sample["_batch"] = selection
        require(type(sample["sample"]) is int and sample["sample"] == n and
                sample["format"] in ("JPEG", "DNG", "CR2"))
        if sample.get("origin") in USB_ORIGINS:
            require(s["mode"] == "USB" and device.get("vid") == "04A9" and
                    device.get("pid") == "32E1" and alias(device.get("model")))
            require(sample.get("model") is None or alias(sample["model"]))
    raw_ids = set()
    for row in raw:
        n = row["sample"]
        require(type(n) is int and 1 <= n <= len(stills) and n not in raw_ids and
                stills[n-1]["format"] in ("DNG", "CR2"))
        raw_ids.add(n)
        crop = row["active_xywh"]
        w, h = row["raw_size"]
        require(isinstance(crop, list) and len(crop) == 4 and
                all(type(v) is int and 0 <= v <= 65535 for v in [w, h, *crop]))
        x, y, width, height = crop
        require(width and height and x+width <= w and y+height <= h)
        stills[n-1]["raw"] = row
    require(len(raw_ids) == sum(p["format"] != "JPEG" for p in stills))
    if s.get("collector_version") == "2.1":
        require(s["geometry"] == geometry(stills) and s["iso_series"] == iso_series(stills))
    # Group snapshots on the original session and complete property inventory.
    # These identifiers are never returned to a console or file.
    key = (s["schema"], s["mode"], s["started"], manifest["settings/camera_properties.json"],
           manifest["device/identification.json"])
    return key, shooting, stills


def summarize(paths):
    sessions = {}
    for path in paths:
        key, shooting, stills = read_archive(path)
        previous = sessions.get(key, (0, []))[1]
        common = min(len(stills), len(previous))
        require(stills[:common] == previous[:common])
        sessions[key] = (shooting, stills if len(stills) >= len(previous) else previous)
    rows = []
    for (_, mode, *_), (shooting, samples) in sessions.items():
        chosen = [p for p in samples if mode == "USB" and p.get("origin") in USB_ORIGINS]
        transfers = [p for p in chosen if positive(p.get("transfer_ms")) and
                     type(p.get("bytes")) is int and 0 < p["bytes"] <= 134217728]
        versions = Counter()
        for p in chosen:
            tags = p.get("canon", {})
            found = {firmware(tags.get(k)) for k in ("Firmware", "SoftwareFirmware")} - {None}
            versions["unknown" if not found else "conflicting" if len(found) > 1 else found.pop()] += 1
        metadata = iso_series(chosen)
        if chosen and "_batch" not in chosen[0]:
            for group in metadata:
                group["metadata_complete"] = False
                group["reasons"].append("legacy selection boundaries unavailable")
        rows.append(dict(mode=mode, setting_readings=shooting, samples=len(samples),
                         usb_stills=len(chosen), usb_file_versions=dict(versions),
                         usb_bounds=geometry(chosen), transfers=len(transfers),
                         transfer_MB_s=round(sum(p["bytes"] for p in transfers) /
                            sum(p["transfer_ms"] for p in transfers) / 1000, 2) if transfers else None,
                         usb_iso_metadata=metadata))
    return dict(archives=len(paths), sessions=rows, controls_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        print(json.dumps(summarize(args.zip), indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, IndexError, TypeError, RuntimeError,
            AttributeError, EOFError, OverflowError, zlib.error, zipfile.BadZipFile):
        parser.exit(1, "Invalid, incomplete or conflicting diagnostic archive. No results accepted.\n")
