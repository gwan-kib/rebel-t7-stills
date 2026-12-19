# ISO and shutter tracking

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Read the latest valid manual or metered setting alongside a simulated still preview.

## Controls and defaults

`set EXPO 1` enables ISO / Tv and the Exposure readout. Default 0, values 0 or 1. `show` prints the current value. `live` draws it. The lab starts at ISO 100 and 1/125 s.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set EXPO 1
show
live
quit
```

Expect `100 1/125` and the preview label. A means metered Auto ISO. A question mark means unavailable.

## How it works

Four read-only property descriptors distinguish selected ISO, metered ISO, manual Tv and automatic Tv. Only four-byte values are interpreted. ISO codes 72–120 plus 128 use the ML display convention. Tv codes 16–152 use the ML lookup, 12 is Bulb. Selecting Auto clears stale ISO until a metered sample arrives. The blocked adapter drops events.

Table lookup is O(1) per event. Display cost is a short text line. Property cadence on 1.1.0 is unknown.

## Evidence and limitations

Contracts check codes for ISO 100, 800, 1600, metered 400, unexpected codes and short payloads, plus 1 second, 1/125, 1/4000 and Bulb. UI tests read the formatted value.

These are nominal lookup values, including 32 s at code 16. Dial rounding, actual exposure and long-shutter labels need 1.1.0 comparison. No guessed exposure structure is dereferenced. Missing metering is not an ISO prediction.

### Turn it off

Set `EXPO` to 0. This changes only the readout.

## Source

- [core/settings.c](../../core/settings.c)
- [vendor/ml/src/display.inc](../../vendor/ml/src/display.inc)
- [platform/2000D.110/module.c](../../platform/2000D.110/module.c)
- [core/hud.c](../../core/hud.c)
- [tests/contracts.c](../../tests/contracts.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
