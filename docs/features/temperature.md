# Temperature and thermal stop

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Interpret thermal status responsibly when evaluating a long sequence.

## Controls and defaults

Use `set DIAG 1` then `show`. Default 0, range 0–1. Health can show unavailable, uncalibrated sensor units or calibrated °C. There is no editable calibration, trip point or bypass.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set DIAG 1
show
quit
```

Expect `temp unavailable` in the normal lab even though memory and timing have simulated values.

## How it works

The typed input distinguishes unknown, unscaled units and independently calibrated readings. A separate Canon thermal-stop flag blocks starts and terminates an active sequence through restoration. No sensor addresses or cross-firmware formula are used.

One state check per sequence tick and a short string when displayed. Sensor accuracy, interval and response time on the body are unknown.

## Evidence and limitations

Host format tests distinguish unavailable from uncalibrated 77. Host and ARM sequence checks stop a pending request when the thermal signal is asserted. There is no physical temperature test.

The raw value 77 has no established temperature meaning. Respect any Canon warning. A later project's formula cannot calibrate this target.

### Turn it off

Set `DIAG` to 0 to hide the status. Protection cannot be disabled by this control.

## Source

- [platform/2000D.110/module.c](../../platform/2000D.110/module.c)
- [core/stills.h](../../core/stills.h)
- [core/sequence.c](../../core/sequence.c)
- [tests/contracts.c](../../tests/contracts.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
