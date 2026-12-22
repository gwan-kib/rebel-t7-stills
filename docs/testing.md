# Reproducible tests and measurements

Use a fresh checkout with [the development pins](building.md). All commands in this section use generated inputs or public metadata. GNU timeout guards each major test process. The high-memory benchmark is separate from CI.

**Bash · Linux or Ubuntu · start in any folder**

On Windows first [open Ubuntu](windows.md). Use the development installation. If the lab is running type `quit` first.

```bash
cd ~/rebel-t7-stills
source .venv/bin/activate
python3 -m pip check
timeout 360 make -j2 check
make examples-test
make bench
```

**Bash · project folder · optional 24 MP test**

Only run this with at least 5 GiB of free Linux memory and 2 GiB of temporary disk. You can skip this benchmark for normal use.

```bash
make bench-photos
```

## Verification layers

| Check | Observed result | Meaning |
|---|---|---|
| `build/contracts` | 235 assertions | Host menu, display, timing, validation and simulated driver |
| `make sanitize` | Same 235 assertions with ASan and UBSan | Invalid inputs and failure paths remained clean for these cases |
| `make arm-test` | 68 target-object checks and 232 separate lab assertions | Linked the unmodified ARM object to four substitute ML services, then ran a lab image with driver support. No formatted string tests in freestanding code |
| `make qemu-test` | 7 debugger tests, 4 storage checks and a second execution of the 68 and 232 checks | Pinned qemu-eos 4.2.1 on a generic Versatile/PB guest. Same ARM tests as Unicorn, counted once |
| `make evidence` | Manifest, PCs, copy sizes and digest references agree. Pinned request code gives 0 then 1 IRQ in separate initial states | Metadata and isolated C branch only |
| `python3 -m unittest discover -s tools/eos2000d -t .` | 91 tests | FlashIF C model, workdir, patching, smoke acceptance, packet, observer and report validation |
| `python3 -m unittest discover -s tests` | 22 tests | File processing, command line, lab integration and image comparisons |
| `make raw-sanitize` | 1, 2, 3 and 4 EV synthetic mosaics passed | Instrumented mean23 and DNG path. Both C sanitizer targets disable LeakSanitizer because of tracing restrictions. No leak check claimed |
| `make docs-test` | Local paths, both indexes, command labels, Bash syntax, JSON and lab commands | Fresh lab directory per transcript. Bash uses syntax checks only. The PowerShell commands are labelled and have not run on Windows here |
| `make examples-test` | 21 distinct companion examples, 16 inputs verified unchanged | Runs the real CLI in a new temporary folder, reopens PNG, TIFF and DNG and checks reports |

[CI](../.github/workflows/check.yml) runs the public check target and all documented desktop operations without private artifacts. [The hosted stills run](https://github.com/gwan-kib/rebel-t7-stills/actions/runs/50522461508) passed on a fresh runner. The [QEMU source workflow](../.github/workflows/qemu-source-build.yml) is a separate environment-dependent build. See [emulation](emulation.md) for the hosted emulator evidence and the optional private Canon startup check. An expected negative-case error on stderr from the batch tests is intentional. The process must exit successfully and print OK for each suite.

The first hosted run rejected an unquoted YAML value ending in a colon inside the pip command. A block scalar fixed parsing. The workflow now checks installed dependencies and runs both public test targets. The emulator workflow runs for relevant changes to main, pull requests and manual dispatch. Only public sources and generated data are used in these private-repository jobs.

## Camera report regressions

[Diagnostic replay](2000D-110/usb-observations.md#offline-regression) uses three private archives. Generated ZIP tests cover selection boundaries, simulation, integrity failures, privacy and ambiguous versions. The Windows job builds the COM readers and tests GUI simulation without a physical camera or Canon SDK. A C renderer test and an independent NumPy calculation check the same generated full-size CR2 at the visible crop. The two recorded JPEG shapes are tested on generated pixels only.

## Image correctness

[The C fixtures](../tests/contracts.c) give known levels, CFA order, stride and individual bins. At black 100 and white 164, site 132 occupies bin 32, site 163 occupies bin 63 without saturating, and 164 counts as clipped. Tests reject invalid CFA, truncated stride, aliasing and overlapping buffers. A high-contrast step marks edges, while a linear transition does not. [Lab tests](../tests/test_lab.py) verify mode labels, colours, settings and interruptions.

[The CR2 generator](../tests/synthetic.py) constructs a little-endian CR2 container with an encoded 6096 × 4051 14-bit lossless JPEG plane. Tests decode and compare every site, then convert and reopen 6020 × 4014 active pixels. Check [dual tests](../tests/test_dual.py) for the channel-ratio tolerances and [matrix](features/conversion.md). The generated D65 chart also checks 24 channel medians in each CFA phase against specified linear sRGB with a single global exposure factor. Maximum absolute errors were 0.000221 and 0.000268 on a 0–1 scale. These are generated inputs with known order and unequal channels. They cannot prove authentic-camera colour or broad compatibility with all versions of RAW editors.

[The merge tests](../tests/test_merge.py) use fixed seeds, shifts, complementary defocus, clipping, noise and moving rectangles. Error is linear RGB root mean square relative to the known clean scene, excluding a 15-pixel border on the 288 × 192 fixture.

| Scene | Single reference RMSE | Merged RMSE | Observation |
|---|---:|---:|---|
| Night, six images | 0.047938 | 0.019950 | About 58% lower. A moved patch is suppressed |
| Focus, two planes | 0.038242 | 0.003021 | About 92% lower. The estimated alignment was +3 rows and −4 columns |

The three-exposure HDR test compares a highlight region to the reference. Its variation increases and fewer pixels saturate. Mean absolute error in the planted moving area stays below 0.025. Two regressions initially failed. A moving red object on green at the same luminance caused approximately 0.4 maximum absolute channel error in the night merge. A reference clipped only in red gave 0.049 maximum error against the expected HDR shoulder. The per-channel mask and saturation-aware weights now keep these below 0.001 and 0.002 respectively. An unrelated frame produces `single frame preferred`. These are reproducible scene-specific observations, without claims about a particular real photograph.

## Performance and failed cases

One x86-64 host run of [the C benchmark](../tools/benchmark.c) averaged 0.285 ms per 320 × 200 preview and 3.460 ms per 960 × 640 RAW analysis. The host App struct occupied 1,384 bytes. Timings vary. No DIGIC performance was inferred.

[The 24 MP benchmark](../tools/bench_photos.py) enlarges synthetic scenes to 6000 × 4000. It tests processing cost, alignment and failure decisions at useful dimensions. It does not add independent optical detail. Wall time includes decoding, merge and verified TIFF output. Peak RSS is for the process, including input generation. These are illustrative single runs. The HDR and correlated-noise cases overlapped other local checks.

| Case | Used | Seconds | Peak MiB |
|---|---:|---:|---:|
| Noise added after enlargement and a moving patch | 6/6 | 14.26 | 2,712 |
| Complementary focus planes | 2/2 | 4.14 | 2,025 |
| ±2 EV and reference | 3/3 | 14.55 | 2,572 |
| Noise enlarged with the scene | 1/6 | 15.04 | 2,573 |

The first single-scale registration rejected the large focus pair after locking onto a repeated texture. Two thumbnail scales and partial whitening restored the match. Clamping comparisons to the range both exposures can observe improved the HDR offset. The benchmark now requires shifts within 1 pixel for night and 3 for focus and HDR. Enlarged noise formed coherent patches. More than 25% was masked, so every extra frame was rejected. That case remains a regression for conservative fallback.

## Failure coverage and exclusions

Missing paths, wrong body, malformed headers, wrong shapes and levels, threshold conflicts, lens loss, memory and storage guards, failed movement, failed release, busy timeout, thermal stop, restore failure, cancellation, interrupted output, existing files and duplicate sources are exercised. File tests inject ENOSPC and MemoryError. The rig restores transient shutter, gain and focus on normal and error exits where possible. Failed restore blocks further starts. A busy interval initially allowed a stale focus confirmation to fire on resumption. The first ready observation now establishes a baseline. Tests also reject unknown modes, Bulb Dual ISO requests and unexpected shutter changes while allowing both per-shot restoration and retention of the previous bracket value. Power-loss durability, real cards, lens backlash, live buttons, thermal calibration and on-camera memory pressure are untested.
