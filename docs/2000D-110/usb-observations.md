# Rebel T7 USB and JPEG observations

## What worked on 21 December 2026

T7 Diagnostics 2.0 read four explicitly selected JPEGs from a physical Rebel T7 over USB on Windows. The collector used the Windows read-only transfer path. It did not trigger a shutter release. This confirms the existing-file picker and metadata analysis for these four files. It leaves remote shooting, new-file detection, CR2 transfer and on-camera software untested.

Three private diagnostic ZIPs were checked. Each contained 18 files plus a SHA-256 manifest. All listed hashes matched, with no duplicate or unlisted members. The earlier collector produced one baseline. The two version 2 exports have the same session start and identical USB properties. The second adds four samples to the first. Count them as one session. The checksums establish internal consistency only.

## Connected camera

| Observation | Interpretation |
| --- | --- |
| Canon EOS Rebel T7, USB `04A9:32E1`, MTP reported by Windows | Device family and model agreed. Other regional names were tested in simulation. |
| WPD and WIA both returned `3-1.1.0` | The suffix agrees with the target. The prefix has no verified interpretation here. The interfaces may share a driver. Keep current firmware compatibility unknown. |
| Seven populated fields out of 136, zero live shooting settings | WPD reported model, device type, protocol, power source and battery. WIA reported picture count and battery. Both reported 50% battery. |
| 23 device property keys, 49 Windows commands, two reported format IDs | One identified as EXIF JPEG. The other was unlabelled. These are Windows capabilities, with no proof of specific raw PTP operations. |
| 33.54 GB capacity, 33.46 GB free | Removable storage only. The previous missing optional object count did not invalidate the byte counts. |
| Five WPD batches, median 4.37 ms | Host timing includes possible caching. No internal camera response deadline follows from it. |

The Canon developer SDK was absent. No Live View frames or repeated SDK settings observations were collected. Preserve the fresh model and firmware requirements for any temporary control. Never use a photo tag to unlock controls.

## Four selected JPEGs

| File evidence | Result |
| --- | --- |
| Model, Canon firmware tag and lens on all four | Rebel T7, `1.1.0`, EF-S 18–55 mm f/3.5–5.6 III |
| JPEG dimensions | One 3984 × 2656 and three 3984 × 2240 |
| Exposure | All ISO 100. Two at 1/160 s and f/8, two at 1/125 s and f/7.1. Focal length 44–45 mm. |
| Canon sensor fields | Width 6096, height 4051, left 88, top 47, right 6087, bottom 4046 |
| USB still transfer | 121.85–133.44 ms per file. Individual rates 18.22–18.56 MB/s. Total bytes divided by total transfer time gives 18.47 MB/s. |

Interpreting both end coordinates as inclusive gives 6000 × 4000. This is a file metadata observation. A CR2 is still needed to compare decoder geometry, Bayer pattern, precision, white and black levels. No JPEG measurement establishes sensor memory addresses, DMA layout or display stride.

The selected test label was ISO progression, but ISO never changed. The shortest interval was 300 ms between two EXIF timestamps. The other gaps exceeded 41 seconds. These observations cannot establish ISO response, burst rate, shutter lag or autofocus timing.

## Development implications

- Exercise the prefixed USB version and sparse properties in offline regression tests. Preserve the distinction between capture metadata and a live identity check.
- Keep the existing-file transfer as an optional way to inspect exposure data. More photographs are unnecessary for loader and memory research.
- Flash identity (KI-019), controller protocol (#41), safe memory and loader handoff (#44), and autonomous execution (#45) remain open in the [firmware project](https://github.com/gwan-kib/magiclantern_simplified_2000D_130/issues). No camera installer or recovery procedure was tested.
- Use the [collector source](../../tools/T7-Diagnostics/README.md) for reproduction. Keep original files, reports, identifiers, capture dates and paths private.

## Offline regression

The [2.1 checker](../../tools/T7-Diagnostics/src/audit.py) replayed all three original archives. The 54 manifest entries matched. Two collection sessions remained after grouping snapshots. Only the later session had transfers. The four USB JPEGs reported 1.1.0, all four inclusive rectangles resolved to (88, 47, 6000, 4000), and the aggregate rate was 18.47 MB/s. The checker found no live shooting settings. The legacy archives omit selection boundaries. They cannot establish a completed controlled test.

The [report builder](../../tools/T7-Diagnostics/src/findings.py) now separates repeated selections and checks the ISO plan against the actual file values. It compares a CR2 MakerNote with that file's own decoded crop when both exist. A difference can reflect the decoder's definition of a visible area. The software never crops the RAW image to match the JPEG rectangle. Independent generated-image checks cover shifted Bayer origins, unequal levels for the two green sites and the observed JPEG dimensions. A real 1.1.0 CR2 is still required for camera-specific validation.
