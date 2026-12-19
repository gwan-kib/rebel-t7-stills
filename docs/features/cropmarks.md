# Cropmarks

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

Compare thirds or alternate compositions without discarding pixels.

## Controls and defaults

`set CROP n` or `--crop n`. Default 0 off, 1 thirds, 2 centred square, 3 centred 16:9. Integer values only.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set CROP 1
live
quit
```

**Bash · project folder · `.venv` active · after `quit`**

If `build/samples` is missing, run `python3 -m companion examples build/samples` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion preview build/samples/focus-0.png --crop 2 -o build/square.png
```

The simulator's `live.ppm` should have two vertical and two horizontal white guides. The desktop command writes a square guide to `build/square.png`.

## How it works

Thirds use integer coordinates. Ratio guides centre the largest rectangle that fits and draw the limiting margins. The unchanged outer edges supply the other sides. The preview layer alone receives these lines.

O(display pixels) in the shared pass with no loaded mask file. Rounding to integer margins can shift an edge by one pixel.

## Evidence and limitations

The C test checks lines at x=21, x=16 and y=4 on a 64 × 32 canvas for the three choices. The PNG test confirms a white thirds guide and intact input bytes.

A canvas with the target aspect may show guides right at the borders. Try a wider or narrower guide. Actual sensor-to-display offsets have no verified 1.1.0 mapping.

### Turn it off

Set `CROP` to 0 or omit `--crop`. No crop needs undoing on the original.

## Source

- [core/imaging.c](../../core/imaging.c)
- [core/options.inc](../../core/options.inc)
- [companion/view.py](../../companion/view.py)
- [tests/contracts.c](../../tests/contracts.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
