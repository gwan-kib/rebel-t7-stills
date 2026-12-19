# Memory, timing and error diagnostics

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Distinguish a missing input from low memory, a full card or a failed command before starting a sequence.

## Controls and defaults

`set DIAG 1` enables Health. Values 0–1, default 0. `show` reports free KiB, last frame time in ms, temperature status and the most recent sequence and draw results. `make bench` measures host CPU separately.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set DIAG 1
set PROGRAM 3
lens 0
show
quit
```

Health should show synthetic 256 KiB and 20 ms. The Sequence row should warn that focus capability is missing.

## How it works

Health formats the latest explicit telemetry. Negative memory means unknown and zero frame time means unavailable. Admission requires at least 64 KiB and enough frame slots for the planned sequence. The guard rechecks resources during a run. Restoration failure is latched separately.

Fixed state and O(1) formatting. No periodic log, card writes or memory scan. The 64 KiB threshold is a conservative lab gate, without a claim about real Canon allocation headroom.

## Evidence and limitations

Tests exercise formatted memory and unavailable temperature, 20 KiB refusal, storage exhaustion after one shot, busy timeout and failed restore lockout. The native benchmark separately times luma and RAW work.

A question mark means no qualified sample. Never infer physical free RAM or responsiveness from the lab. A failed restoration warrants stopping. If files will not publish, verify destination space and permissions separately.

### Turn it off

Set `DIAG` to 0. Resource and thermal checks stay active.

## Source

- [platform/2000D.110/module.c](../../platform/2000D.110/module.c)
- [core/sequence.c](../../core/sequence.c)
- [tools/benchmark.c](../../tools/benchmark.c)
- [tests/contracts.c](../../tests/contracts.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
