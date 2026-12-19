# Intervalometer

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Rehearse a hands-free series for changing light, long processes or self-portraits.

## Controls and defaults

Set `PROGRAM 1`. `DELAY` is 0–3600 seconds, default 0. `PERIOD` is 1–3600 seconds, default 5. `COUNT` is 1–999 photos, default 10. All increments are one. `run` arms and polls immediately. `tick` advances milliseconds.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PROGRAM 1
set DELAY 2
set PERIOD 5
set COUNT 2
run
tick 1999
tick 1
tick 5000
quit
```

No shot before 2 s, then releases at 2 s and 7 s in a single group. Expect one restore.

## How it works

Record a wrap-safe deadline. Permit at most one acknowledged shot per ready tick. Schedule the next deadline relative to that release, avoiding a burst of overdue shots. Check storage for the requested count before starting.

O(1) state update per poll. Expected duration to last shot is delay + (count − 1) × period plus readiness delays. A continuous 60-second busy wait stops the run.

## Evidence and limitations

C checks crossed a 32-bit clock wrap, verified exact deadlines and single restore. Lab and module checks cancel by portable Menu and handle input interruption.

If a run will not start, check count against capacity. A long exposure, review or busy card can extend spacing. The simulator only advances on explicit ticks.

### Turn it off

Use `cancel` then `set PROGRAM 0`. Start / stop also cancels an active module sequence.

## Source

- [core/sequence.c](../../core/sequence.c)
- [platform/2000D.110/module.c](../../platform/2000D.110/module.c)
- [tests/contracts.c](../../tests/contracts.c)
- [tests/test_lab.py](../../tests/test_lab.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
