# T7 Dual ISO CR2 to DNG

**Desktop processing only.** The camera has no converter or verified Dual ISO capture path.

Develop already-interleaved full-size T7 CR2 stills on a desktop. Normal exposures should skip. The tests exercise generated Canon-shaped files and known mosaics.

## Controls and defaults

Use `python3 -m companion convert FILE... -o DIRECTORY`. A batch processes one input at a time with a fixed 180 s reconstruction limit per file. There is no forced Bayer or gain override. A new output is named after each input stem.

## Try it

**Bash · project folder · `.venv` active**

Use [Ubuntu on Windows](../windows.md) or a [Linux terminal](../building.md). If `build/raw` is missing, run `python3 tests/synthetic.py build/raw` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion convert build/raw/*.CR2 -o build/converted-example
```

Expect one 6020 × 4014 GBRG DNG near 2 EV and a normal-file skip. Use a new directory on every run. Reopen the DNG and compare neutral tones and clipping at 100%.

## How it works

The header gate accepts the four Canon aliases. LibRaw decodes a 6096 × 4051 mosaic and reports the CFA. Robust row-pair evidence screens for 0.68–4.35 EV alternating fields. The adapted ML mean23 engine measures black, matches gains, interpolates, suppresses stripes and aliases, and smooths chroma. Even left crop and vertical parity determine the output CFA. The writer crops masked borders and one trailing odd row if needed, records black/white, D65 ColorMatrix1 and normalized inverse WB gains, and verifies pixels and decoder order before publication.

The D65 XYZ-to-camera matrix, divided by 10,000, is recorded in `companion/dual.py`.

| Output channel | X | Y | Z |
|---|---:|---:|---:|
| R | 8300 | −2110 | −1120 |
| G | −4917 | 12694 | 2482 |
| B | −938 | 2141 | 5666 |

DNG tag 33422 uses the true output origin. RGGB is encoded as 0,1,1,2 and GBRG as 1,2,0,1. Hard-coding red first would mislabel the second pattern. See [source comparison](../reuse.md).

One process per source. Multiple O(pixels) arrays, including 20-bit intermediates stored in 32-bit words. Budget a few GiB free for a full job and about 46 MiB output per 6020 × 4014 DNG. Local generated-file conversion took seconds.

## Evidence and limitations

The matrix matches the pinned LibRaw EOS 1500D entry. Tests verify exact coefficients, D65 illuminant, RGGB and GBRG tags, known channel ratios within 0.04, low residual row bands and mean RGB differences below two 8-bit levels across phases. LibRaw reopened the full synthetic output. Four gain cases passed sanitizers.

An additional [eight-patch test](../../tests/test_dual.py) generates two noisy 2 EV mosaics from specified linear sRGB colours, the D65 XYZ transform and a separate copy of the published coefficients. After reconstruction and DNG export, LibRaw renders them to linear sRGB. One grey patch sets overall brightness. No per-channel fit is allowed. The largest absolute error across the patch medians on a 0–1 scale was 0.000221 for RGGB and 0.000268 for GBRG. The acceptance bound is 0.003. This checks the direction of the colour transform, channel order and neutral encoding under the assumed matrix. It cannot establish whether the matrix matches an individual sensor.

No authentic T7 Dual ISO frame or neutral chart was available. D65 is the fallback when WB is invalid. Very dark frames can skip, repetitive rows can mislead the detector and chroma or resolution loss can remain. Do not force an inconclusive result. File metadata beyond colour, model and orientation is intentionally limited.

### Turn it off

Skip conversion or interrupt the desktop job. Keep original CR2s. No camera-side switch exists.

## Source

- [companion/dual.py](../../companion/dual.py)
- [vendor/ml/modules/dual_iso/cr2hdr.c](../../vendor/ml/modules/dual_iso/cr2hdr.c)
- [tests/synthetic.py](../../tests/synthetic.py)
- [tests/test_dual.py](../../tests/test_dual.py)
- [tools/check_raw.py](../../tools/check_raw.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
