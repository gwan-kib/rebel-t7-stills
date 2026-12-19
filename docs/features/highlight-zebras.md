# Highlight zebras

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

Find near-white areas in a still Live View simulation before checking RAW exposure.

## Controls and defaults

`set HIGH 245` or `--high 245`. Default 0 off. Active range 1–255, step 1. Active LOW must be smaller.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set HIGH 245
live
quit
```

**Bash · project folder · `.venv` active · after `quit`**

If `build/samples` is missing, run `python3 -m companion examples build/samples` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion preview build/samples/hdr-2.png --high 245 -o build/bright.png
```

Look for red diagonals at the right edge of the luma ramp.

## How it works

Preview luma at or above the threshold receives red stripes for four of every eight diagonal positions. Saved photographs are never marked.

One threshold and a shared stripe pattern per display pixel. O(pixels) with no additional full-size buffer beyond the overlay.

## Evidence and limitations

A 64 × 32 known ramp produced red at the expected bright position. C checks reject overlapping threshold settings. The CLI rejects HIGH 150 with LOW 220.

A bright preview is affected by picture style. It cannot quantify RAW saturation. Peaking or a red false-colour region may hide stripes. Disable those layers to isolate the warning.

### Turn it off

Set `HIGH` to 0 or omit `--high`.

## Source

- [core/imaging.c](../../core/imaging.c)
- [core/settings.c](../../core/settings.c)
- [companion/view.py](../../companion/view.py)
- [tests/contracts.c](../../tests/contracts.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
