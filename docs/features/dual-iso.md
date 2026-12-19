# Single-shot Dual ISO

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Plan an alternating-gain RAW exposure to retain highlights in the low-gain rows and lift shadows from high-gain rows. Actual sensor programming remains disabled.

## Controls and defaults

`PROGRAM 7` requests one shot. `GAIN` 0 auto (default), 1 for 200, 2 for 400, 3 for 800 or 4 for 1600. Base ISO must be fixed 100, 200 or 400. The selected recovery must be higher. Requires RAW, metering, a timed shutter (Tv code 16–152, Bulb excluded), highlight headroom and Highlight Tone Priority off.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PROGRAM 7
run
set GAIN 4
run
quit
```

At the lab base of 100, expect one request with recovery 800 and a second group with 1600. No CR2 is captured.

## How it works

Auto aims three stops above base and caps at 1600. Thus 100 → 800, 200 → 1600 and 400 → 1600. This is automatic recovery selection with known base ISO. A clipped meter signal, unknown exposure, unsupported pair, Bulb or HTP blocks the request. The simulated driver restores its original alternate gain.

O(1) policy and one acknowledged release. No verified timing or dynamic-range gain on the camera. Offline reconstruction is a separate full-frame pass.

## Evidence and limitations

Tests cover auto and fixed selection, base 125 and 800 rejection, equal gain, highlights, HTP, non-RAW, failed release, thermal stop and restore. The target lacks every gain-writing primitive.

No CMOS table location, patch, gain pairing or safe restoration is known for 1.1.0. This policy cannot make a normal CR2 into a Dual ISO original. Real interlacing can cause lost vertical detail, aliasing, banding and colour artifacts. Retain the original and inspect at full size.

### Turn it off

Set `PROGRAM 0`. Each completed lab request already restores the simulated state.

## Source

- [core/settings.c](../../core/settings.c)
- [core/sequence.c](../../core/sequence.c)
- [tests/rig.h](../../tests/rig.h)
- [tests/contracts.c](../../tests/contracts.c)
- [companion/dual.py](../../companion/dual.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
