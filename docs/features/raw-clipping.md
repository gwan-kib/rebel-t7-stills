# RAW clipping warnings

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

Locate photosites at the black floor or saturation during review and inspect the RGB counts before deciding whether to reshoot.

## Controls and defaults

`set CLIP 1` enables RAW clip. Range 0–1, default 0. Use `review`. Desktop `review` returns `under_rgb`, `over_rgb`, `black` and `white`. There are no manual thresholds for RAW.

## Try it

From a [built checkout](../building.md) start `build/stilllab` in a fresh writable directory using the [lab instructions](../README.md). Type the following commands. `quit` ends the session.

```lab
set CLIP 1
review
```

Run this from the project root after `python3 tests/synthetic.py build/raw` has generated the [sample inputs](../companion.md). Use a new output name on subsequent runs.

```sh
python3 -m companion review build/raw/normal.CR2 -o build/clipping.png
```

Expect blue at the dark end, red at the bright end and 2,600 saturated synthetic sites.

## How it works

Each site at or below black sets a blue marker. Each site at or above white sets red. Red wins when multiple sites land on the same display pixel. Counts retain the original site resolution. Desktop backing is a neutral, square-root-scaled rendering of Bayer tile means in sensor coordinates.

The same single pass supplies counts and graph. A 320 × 200 mask consumes 64,000 bytes. No extra RAW plane is written.

## Evidence and limitations

Tests check exact counts and marker colours on a small padded frame, reject bad levels and Bayer arrangements, and check red in the exported lab PPM.

Black noise can trigger blue without proving useful detail is lost. The desktop uses median channel black and decoder white. Markers under text or graph may be covered. These values are unrelated to the adjustable Live View zebras.

### Turn it off

Set `CLIP` to 0 or skip desktop review.

## Source

- [core/imaging.c](../../core/imaging.c)
- [companion/view.py](../../companion/view.py)
- [tools/render.c](../../tools/render.c)
- [tests/contracts.c](../../tests/contracts.c)
- [tests/test_lab.py](../../tests/test_lab.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
