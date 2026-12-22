"""Read-only comparisons. A guide name is a request, never a measurement."""
from collections import defaultdict
import math

ISO_PLAN = (100, 400, 1600, 6400)
BOUNDS = ("SensorWidth", "SensorHeight", "Left", "Top", "Right", "Bottom")


def rectangle(tags):
    """Canon MakerNote inclusive bounds, in full-file coordinates."""
    if not any(field in tags for field in BOUNDS):
        return None
    values = [tags.get(field) for field in BOUNDS]
    if any(type(v) is not int for v in values):
        return "invalid"
    w, h, x, y, right, bottom = values
    if not (0 <= x <= right < w <= 65535 and 0 <= y <= bottom < h <= 65535):
        return "invalid"
    return [x, y, right - x + 1, bottom - y + 1]


def geometry(samples):
    result = []
    for sample in samples:
        bounds = rectangle(sample.get("canon", {}))
        raw = sample.get("raw", {})
        crop = raw.get("active_xywh")
        if bounds is None and crop is None:
            continue
        row = dict(sample=sample["sample"], maker_xywh=bounds, decoder_xywh=crop,
                   comparison="unpaired")
        if bounds == "invalid":
            row["comparison"] = "invalid MakerNote"
        elif bounds and crop and sample["format"] == "CR2":
            # Compare only measurements from the same file. LibRaw can
            # intentionally include a different margin than the JPEG.
            row["comparison"] = "same" if bounds == crop else "different"
            row["decoder_minus_maker"] = [a-b for a, b in zip(crop, bounds)]
        result.append(row)
    return result


def positive(value):
    return type(value) in (float, int) and 0 < value <= 1e7 and math.isfinite(value)


def iso_series(samples):
    """Test each selection independently. No inference about light or framing."""
    groups = defaultdict(list)
    for sample in samples:
        if sample["test"] == "ISO progression":
            key = (sample.get("_batch"), sample.get("origin"), sample.get("model"), sample["format"])
            groups[key].append(sample)
    rows = []
    for group in groups.values():
        data = [s.get("exif", {}) for s in group]
        iso = [v.get("ISO") for v in data]
        values = sorted({v for v in iso if type(v) is int and 0 < v <= 1_000_000})
        reasons = []
        if any(type(v) is not int or not 0 < v <= 1_000_000 for v in iso):
            reasons.append("missing or invalid ISO")
        if len(values) == 1:
            reasons.append("ISO never changed")
        missing = sorted(set(ISO_PLAN) - set(values))
        if missing:
            reasons.append("missing ISO " + ", ".join(map(str, missing)))
        for key, label in (("FNumber", "aperture"), ("ExposureTime", "shutter")):
            readings = [v.get(key) for v in data]
            if not all(positive(v) for v in readings):
                reasons.append("missing " + label)
            elif len(set(readings)) > 1:
                reasons.append(label + " changed")
        if len({tuple(s.get("dimensions", ())) for s in group}) > 1:
            reasons.append("image dimensions changed")
        rows.append(dict(samples=[s["sample"] for s in group], iso=values,
                         metadata_complete=not reasons, reasons=reasons))
    return rows
