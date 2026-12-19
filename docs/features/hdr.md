# Automatic HDR bracket and merge

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

Hold aperture and ISO steady, vary shutter speed and combine a high-contrast scene. The bracket runs only with a simulated camera. You can merge existing photos now.

## Controls and defaults

`PROGRAM 5`. `EV` 1 or 2 stops, default 1. `HDR_N` 3 or 5 shots, default 3. Requires manual exposure and known shutter limits. For desktop supply 2–40 distinct files with unique relative `--ev` values in −6 to +6 including zero.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PROGRAM 5
set EV 2
run
tick 1000
tick 1000
quit
```

**Bash · project folder · `.venv` active · after `quit`**

If `build/samples` is missing, run `python3 -m companion examples build/samples` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion hdr build/samples/hdr-*.png --ev=-2,0,2 -o build/window.tif
```

Expect −2, 0 and +2 EV requests in one group, then a restore. The example uses the same relative stops.

## How it works

The engine checks the entire symmetric Tv span and starts with the shortest exposure. Before each release it checks that ISO is unchanged and Tv is either the saved starting value or the previous requested step. An unrelated change ends the bracket and invokes restoration. The desktop aligns to zero EV, compensates each stop and favours midtones. Clipping in any channel reduces the reference weight to a small fallback. Candidate pixels with a clipped channel are excluded. Comparing both luminance and individual RGB changes with a blurred exposure prediction allows the mask to catch movement even at equal brightness. A frame above 50% mask coverage is rejected. A smooth shoulder above linear 0.5 compresses highlights into a display TIFF.

One ready tick per request. Shutter and write times dominate on a future backend. The 24 MP three-frame synthetic merge took 14.55 s and 2,572 MiB peak here.

## Evidence and limitations

Tests verified ordered offsets including a five-frame ±4 EV span, recognition of a previous step, refusal of an unrelated shutter change, out-of-range refusal, mid-run full storage and shutter restoration. Synthetic highlights retained more variation with fewer saturated pixels. The merge suppressed a moving patch, retained the reference colour under equal-brightness motion and recovered a clipped red patch within 0.002 of its expected tone-mapped channels. Large-image shifts were within three pixels.

The result is a tone-mapped sRGB image. Severe clipping, nonlinear JPEG curves, inconsistent WB and motion in fully clipped regions can defeat alignment or ghost rejection. Check the report and compare originals.

### Turn it off

Use `cancel` then `set PROGRAM 0`. Desktop merges leave all exposures on disk.

## Source

- [core/sequence.c](../../core/sequence.c)
- [companion/merge.py](../../companion/merge.py)
- [tests/contracts.c](../../tests/contracts.c)
- [tests/test_merge.py](../../tests/test_merge.py)
- [tools/bench_photos.py](../../tools/bench_photos.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
