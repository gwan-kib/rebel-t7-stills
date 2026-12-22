# What USB can establish

A green result means the named observation succeeded in the selected mode. Only USB runs can be physical observations. LOCAL means user-selected files with no proof of ownership, body or firmware. SIMULATION is synthetic. Yellow marks partial data or work still to do. Red marks unavailable evidence. The following dependencies remain open regardless of the ZIP.

| Question | Best evidence from this app | What still needs proof |
| --- | --- | --- |
| KI-019, flash manufacturer and device, ROM0 | None. The card capacity describes removable media. | Independent chip identification from matching board documentation, a validated diagnostic or expert board inspection. ROM1 is 32 MiB in the project manifest. ROM0 failed its logged hash and repeats a constant word. Do not repair by assumption. |
| #41, first controller request and response | No exposed controller traffic. PTP is a different layer. | The paired reset-window runs show a guest-triggered exchange in the experimental model. Require independent T7 protocol corroboration, for example a validated existing trace. |
| #44, physical RAM, free memory, ownership and cache | No heap or cache telemetry. Remaining shots and file sizes cannot substitute. | Establish a reserved region throughout startup and buffer use, prove the target loader and cache handoff. Continue exact-ROM offline lifetime analysis. The historical reservation overlaps a Canon heap. |
| #45, autonomous launch and return | No startup logs or execution controls in the supported property set. | Repeat positive and failing controls with the verified #44 path. Debugger dispatch into virtual RAM proves only the emulator regression. |
| Stills display, peaking, zebras and motion | Decoded JPEG dimensions, clipped preview counts, edge proxy, USB preview latency, optional geometry. | Internal pixel layout, stride, lock lifetime, exposure synchronization, refresh and routing need matching platform evidence. USB JPEG has no unpacked row stride. |
| Sensor and RAW review | CR2 active rectangle, per-site counts, colour transforms and WB support offline regression. | Confirm on original 1.1.0 CR2s. These values describe the file decoder, not the live sensor DMA layout. |
| Exposure, shutter, focus, lens, bracketing, burst | Readable properties, EXIF intervals, transfer speed and SDK changes where exposed. | Internal readiness, motor endpoints, AF acquisition time, shutter lag and safe restoration require separately validated instrumentation. No remote shutter call exists. |
| Temperature, hardware revision and logs | An optional EOS MakerNote temperature code is an uncalibrated sample. No hardware revision or diagnostic log reader. | Independent board identification, thermal calibration and validated internal telemetry. Do not set thresholds from a single tag. |

## How to use the results

1. Verify SHA256SUMS.txt against each listed member and reject unlisted files. The manifest detects changes and is not a signature.
2. Check summary.json mode, model and compatibility, then each property's source and status. Keep WIA type codes, WPD GUIDs and Canon codes separate. A missing value never means zero. Check USB observations against the camera menu before treating them as verified on the user's body.
3. Check each sample's origin. A USB report may contain local files. File metadata can be edited, and camera files may have been captured on a different body. Compare sample numbers within a single run. Repeat with original paired CR2 and JPEG files. Store captures and private archives separately from code.
4. Use regression tests to compare clipping counts and dimensions with rebel-t7-stills. Exercise preview overlays, exposure unit conversion, parser handling and timing distributions offline. Never copy firmware addresses from another release. Keep the loader, memory and installer gates closed.
