# False colour and legend

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

Read a scene's brightness zones without judging brightness from the monitor alone.

## Controls and defaults

`set FALSE 1` enables a five-zone luma palette and labelled key. Values 0 or 1, default 0. Desktop flag `--false`.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set FALSE 1
live
quit
```

**Bash · project folder · `.venv` active · after `quit`**

If `build/samples` is missing, run `python3 -m companion examples build/samples` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion preview build/samples/hdr-1.png --false -o build/zones.png
```

Read the lower legend from left to right. Zone starts are 0, 16, 64, 192 and 240.

## How it works

Blue covers 0–15, cyan 16–63, grey 64–191, yellow 192–239 and red 240–255. The separate display layer adds a five-segment colour key and numeric glyphs after the main overlay pass.

O(display pixels). The legend uses the bottom roughly 1/32 of the canvas plus a ten-pixel label band. Desktop output requires at least 160 × 48 after fitting.

## Evidence and limitations

Host and ARM contracts checked mid-grey and both legend ends. The PNG regression checks all five swatches and white guide intersection. Lab PPM tests count five bottom-row colours.

These are preview codes, without calibrated stops or skin-tone targets. The legend can hide the bottom of the scene. Turn off peaking and zebras when reading the unbroken palette.

### Turn it off

Set `FALSE` to 0 or omit `--false`.

## Source

- [core/imaging.c](../../core/imaging.c)
- [core/hud.c](../../core/hud.c)
- [tests/test_lab.py](../../tests/test_lab.py)
- [tests/test_merge.py](../../tests/test_merge.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
