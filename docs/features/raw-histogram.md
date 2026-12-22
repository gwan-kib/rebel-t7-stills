# RAW histogram

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

Inspect the distribution of individual sensor values during simulated immediate review or on a copied T7 CR2. The tones in a processed preview can differ substantially.

## Controls and defaults

`set HIST 1` enables RAW graph. Range 0–1, default 0. `review` supplies an immediate review event. The desktop `review` command always includes both graph and clipping.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set HIST 1
review
quit
```

**Bash · project folder · `.venv` active · after `quit`**

If `build/raw` is missing, run `python3 tests/synthetic.py build/raw` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion review build/raw/normal.CR2 -o build/histogram.png
```

The simulator shows RAW REVIEW, three strips at bottom left and 64,000 synthetic sites. The separate Bash command reads the generated full-size CR2, prints counts and saves `build/histogram.png`.

## How it works

Black and lower go to bin 0. White and higher go to 63. Interior values use floor((site − black) × 64 / (white − black)). CFA phase at the visible crop selects the channel and its black and white levels. An odd margin can move the first visible site. Green has two sites per tile. The common peak sets the scale. Review and Live View use separate entry points.

O(sites + canvas) time and 796 bytes of counts. The host measured about 3.5 ms at 960 × 640 sites with clipping. A full sensor pass can cost far more.

## Evidence and limitations

Known sites with black 100 and white 164 hit bins 0, 32 and 63 as expected. A generated CR2 produced 24,170,300 active sites with exactly that many bin contributions.

The strips use a linear axis. A populated endpoint alone does not prove clipping. Inspect the separate counters. Absent a valid review buffer, use the desktop command. Reduced sampling can miss small highlights.

### Turn it off

Set `HIST` to 0. On the desktop omit the review command.

## Source

- [core/imaging.c](../../core/imaging.c)
- [platform/2000D.110/frames.c](../../platform/2000D.110/frames.c)
- [companion/view.py](../../companion/view.py)
- [tests/contracts.c](../../tests/contracts.c)
- [tests/test_dual.py](../../tests/test_dual.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
