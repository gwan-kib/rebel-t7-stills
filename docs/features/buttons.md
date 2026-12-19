# Button handling and cancellation

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Cancel an armed sequence without swallowing the photographer’s normal controls.

## Controls and defaults

`cancel` injects a portable Menu event in the lab. The callback listens for ML Menu, Play, half-shutter and full-shutter press events. All return 1 for pass-through. No configurable remap. Start / stop also cancels when reselected in the module.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PROGRAM 1
set DELAY 10
run
cancel
tick 11000
quit
```

Expect Cancelled and no shots after the delay.

## How it works

A press sets a pending flag. The next frame or shoot-task callback handles restoration outside the key handler. Other events, including the portable Trash event, pass through unchanged.

O(1) per event. Cancellation latency is one service opportunity plus driver completion. A 20 ms lab frame is an example, never a physical bound.

## Evidence and limitations

The object harness passed all portable codes 0–38. Separate lab checks exercise ignoring Trash, acting on Menu and restoring once. The delayed example confirms no later scheduled release.

These are logical ML events. The physical button codes, GUI integration and concurrency on this model are unresolved. A forwarded shutter press could still cause a normal Canon exposure.

### Turn it off

Use `cancel` then `set PROGRAM 0`, or exit the lab. No Canon remapping persists.

## Source

- [platform/2000D.110/module.c](../../platform/2000D.110/module.c)
- [vendor/ml/src/module.h](../../vendor/ml/src/module.h)
- [tests/target.c](../../tests/target.c)
- [tests/contracts.c](../../tests/contracts.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
