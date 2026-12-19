# Motion detection

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Rehearse an automatic release when a subject changes part of a stationary frame.

## Controls and defaults

`PROGRAM 2` requires Live View. `SENSE` is 1–10, default 5. `COOL` is 100–10000 ms in 100 ms increments, default 1000. `COUNT` is 1–999, default 10. `scene 0–255` changes the synthetic luma offset. Use `tick` to sample.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PROGRAM 2
set COUNT 2
run
scene 90
tick 100
scene 0
tick 100
scene 90
tick 1000
quit
```

Expect shots on the first and third changes. The middle change is within cooldown.

## How it works

Average 2 × 2 luma patches on a 16 × 12 grid. At least four cells must change by 60 − 5 × SENSE or more. The first sample is the baseline. A busy period discards the old baseline. Cooldown does not queue stale triggers.

192 cells and 768 sampled pixels per poll, 192 bytes for the grid. Default threshold is 35 luma codes. Minimum input is 32 × 24.

## Evidence and limitations

The lab triggers on a synthetic change. Contracts ignore a small change, trigger a large one, suppress an early repeat, ignore a stationary scene after cooldown and stop at count.

Lighting changes or camera shake can cause false triggers. Small subjects can fall between samples. Reduce sensitivity or increase cooldown for noisy scenes. Missing preview data stops the program.

### Turn it off

Use `cancel` then `set PROGRAM 0`.

## Source

- [core/sequence.c](../../core/sequence.c)
- [core/stills.h](../../core/stills.h)
- [tools/stilllab.c](../../tools/stilllab.c)
- [tests/contracts.c](../../tests/contracts.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
