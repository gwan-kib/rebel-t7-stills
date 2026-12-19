# Magic Lantern Still menu

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Explore the available options and check warnings before arming any simulated capture.

## Controls and defaults

In the lab type `show`. Set an ID with `set ID value`. The same selector callback cycles by the option quantum and wraps. All display aids and Sequence start off. `reset` restores all 23 defaults when idle.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
show
set CROP 1
show
reset
show
quit
```

Find Crop guide, confirm Thirds, then Off. Look for the explanation beside each row.

## How it works

The module registers 23 options plus Start / stop, Exposure, Health and Reset stills. Help comes from a shared option table. Updates add warnings for invalid combinations, missing data or an unavailable driver. Options freeze while running.

One update per visible row, O(27) for the full list and fixed storage. Screen refresh time on a T7 is unknown.

## Evidence and limitations

The host exercised every update callback and readout. ARM tests checked matching identity, registration, refusal of all seven programs without a driver and removal.

The tab is available inside the synthetic host. If `show` fails on startup, try an empty lab directory. An invalid saved option can block the lab before the first prompt.

### Turn it off

Use `reset` or turn off individual items. `quit` unloads the simulated module.

## Source

- [core/options.inc](../../core/options.inc)
- [platform/2000D.110/module.c](../../platform/2000D.110/module.c)
- [tools/stilllab.c](../../tools/stilllab.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
