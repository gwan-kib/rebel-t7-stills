# Computational night mode

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

Average repeated exposures of a dark, steady scene while protecting areas that moved. Use a well-composed first image as the reference.

## Controls and defaults

`PROGRAM 6`. `NIGHT_N` 2–16 by one, default 6. Lock manual exposure. Tick whenever the simulator is ready. Desktop `night` accepts 2–40 equally exposed files in order.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PROGRAM 6
set NIGHT_N 3
run
tick 1000
tick 1000
quit
```

**Bash · project folder · `.venv` active · after `quit`**

If `build/samples` is missing, run `python3 -m companion examples build/samples` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion night build/samples/night-*.png -o build/evening.tif
```

Expect three simulated requests with zero EV offset and one restore. The separate desktop example uses all six generated night photos.

## How it works

The engine verifies stable ISO and shutter between requests. Desktop registration shares HDR alignment. A blurred luminance difference above max(0.033, 10% of reference) masks moving areas. An additional test on each linear RGB channel masks a blurred difference above 0.095 + 0.18 × predicted channel value. This catches a colour change at constant brightness. A 5 × 5 maximum filter expands the mask. Over 25% masked or a weak match rejects the candidate. Average accepted linear RGB. When only the reference survives the report says `single frame preferred`.

One exposure per ready poll. Independent random noise ideally falls by about the square root of the accepted count. Six 24 MP synthetic frames took 14.26 s and 2,712 MiB peak on this host.

## Evidence and limitations

The seeded six-frame case reduced interior linear-RGB RMSE from 0.047938 to 0.019950 and masked the moving patch. An equal-brightness red object moving over green left the reference patch within 0.001 per channel. A 24 MP burst matched shifts within one pixel. Correlated enlarged noise rejected all five extra frames.

Fix white balance and framing. Lighting changes, large moving subjects and structured noise can favour one frame. The first image anchors the decision, so place the strongest one first. This is a burst of stills with no temporal recording.

### Turn it off

Use `cancel` then `set PROGRAM 0`. Retain the reference if the merge report advises one frame.

## Source

- [core/sequence.c](../../core/sequence.c)
- [companion/merge.py](../../companion/merge.py)
- [companion/examples.py](../../companion/examples.py)
- [tests/test_merge.py](../../tests/test_merge.py)
- [tools/bench_photos.py](../../tools/bench_photos.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
