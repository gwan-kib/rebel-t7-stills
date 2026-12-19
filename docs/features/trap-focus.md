# Trap focus

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Simulate a release as a moving subject enters a prefocused plane.

## Controls and defaults

`PROGRAM 3`. `COUNT` 1–999, default 10. `COOL` 100–10000 ms by 100, default 1000. The lab accepts `lens 1` for capability, `lens 0` to remove it and `focus 0` or `focus 1` for confirmation. Focus starts unconfirmed.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PROGRAM 3
set COUNT 2
run
focus 1
tick 10
tick 1000
focus 0
tick 1
focus 1
tick 1
quit
```

The held confirmation produces no extra exposure. Loss and reacquisition allow the second shot.

## How it works

Snapshot the initial confirmation state. Only a false-to-true edge outside cooldown requests release. After a busy or review gap the first ready sample resets the baseline. A confirmation held through the gap cannot cause a delayed release. Recheck capability on every poll. The module never drives the lens for trap focus.

O(1) per event. Quantization equals the input polling interval and a brief confirmation can be missed. No physical latency is measured.

## Evidence and limitations

C tests reject missing confirmation, check held-focus suppression, discard stale confirmations across busy and review periods and re-arm after a falling edge. Synthetic lab tests exercise count and completion.

A continuously confirmed initial state waits for a new edge. A visible Canon focus indication alone cannot establish compatibility. See the lens guide. All real lenses remain unqualified.

### Turn it off

Use `cancel` then `set PROGRAM 0`.

## Source

- [core/sequence.c](../../core/sequence.c)
- [tests/contracts.c](../../tests/contracts.c)
- [tests/rig.h](../../tests/rig.h)
- [tools/stilllab.c](../../tools/stilllab.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
