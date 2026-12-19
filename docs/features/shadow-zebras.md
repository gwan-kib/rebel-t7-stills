# Shadow zebras

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

Identify blocked-up shadows in a rendered preview and compare them with post-shot RAW statistics.

## Controls and defaults

`set LOW 12` or `--low 12`. Default 0 off. Active range 1–254, step 1. Keep LOW below any enabled HIGH.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set LOW 12
live
quit
```

**Bash · project folder · `.venv` active · after `quit`**

If `build/samples` is missing, run `python3 -m companion examples build/samples` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion preview build/samples/hdr-0.png --low 60 -o build/shadows.png
```

Blue diagonal marks should appear at the dark left edge of the test image.

## How it works

The blue layer uses an inclusive lower-luma threshold and the same four-on, four-off display pattern as highlight zebras. No camera exposure settings change.

O(pixels) with constant extra state. The check shares the preview loop and one-byte output plane.

## Evidence and limitations

Known luma zero produced blue and high luma produced red in the same test. Invalid order was rejected and input memory was checked for aliasing.

A blue warning can reflect a dark picture style. Check RAW review for the sensor floor. If there are no marks, try the lab ramp with other layers disabled.

### Turn it off

Set `LOW` to 0 or omit `--low`.

## Source

- [core/imaging.c](../../core/imaging.c)
- [core/settings.c](../../core/settings.c)
- [companion/view.py](../../companion/view.py)
- [tests/contracts.c](../../tests/contracts.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
