# Focus peaking

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

See high-contrast edges while composing a still or inspecting an exported image.

## Controls and defaults

`set PEAK 48` marks qualifying edges green. Default 0 off, 4–96 in increments of 4. Higher values mark fewer edges. The CLI uses `--peak` with the same units.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PEAK 48
live
quit
```

**Bash · project folder · `.venv` active · after `quit`**

If `build/samples` is missing, run `python3 -m companion examples build/samples` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion preview build/samples/focus-0.png --peak 48 -o build/edges.png
```

Expect green edges around the sharp checkerboard, with much less response on the smooth ramp.

## How it works

Take the absolute four-neighbour Laplacian of preview luma. Skip the one-pixel border. Draw at or above threshold on a disjoint canvas. Peaking can cover zebra colours.

Four neighbours per interior display pixel, O(pixels), constant additional state. All five preview aids together took about 0.3 ms on a 320 × 200 host pass.

## Evidence and limitations

The sharp step marked both edge pixels while a gradual linear transition left both clear. Tests also reject overlapping source and destination. The preview command leaves the original bytes unchanged.

Noise and fine texture also produce high-frequency signals. Raise the threshold, try a brighter preview or turn off other overlays. This is a visual aid without a focus-distance measurement.

### Turn it off

Set `PEAK` to 0 or omit `--peak`.

## Source

- [core/imaging.c](../../core/imaging.c)
- [core/hud.c](../../core/hud.c)
- [companion/view.py](../../companion/view.py)
- [tests/contracts.c](../../tests/contracts.c)
- [tests/test_merge.py](../../tests/test_merge.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
