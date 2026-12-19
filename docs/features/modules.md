# Module loading and unloading

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Exercise ML module metadata and lifecycle with the simulated ML host.

## Controls and defaults

`build/stilllab` loads the one built-in `t7still` module. `show` lists it and `quit` unloads it. No arbitrary plug-in loader, card auto-load setting or user-adjustable range is exposed.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PROGRAM 4
run
quit
```

The first simulated frame is recorded, then interrupted cleanup restores state.

## How it works

ML API 8 tables export the module name, init/deinit, callbacks, property handlers and configuration references. Init checks the exact body and version. The target object deliberately starts blocked. Unload removes its rows.

The ARM object measured 15,004 bytes text, 2,072 data and 2,400 BSS with the reference toolchain. Linker overhead, heap and stack are additional.

## Evidence and limitations

`make arm-test` checks defined tables, no simulation connector in the real target, and only the expected service and EABI imports. The unmodified object runs through the lifecycle with substitute services.

Undefined imports are expected for this relocatable build. There is no qualified on-camera ML loader. Never rename the object into a card module.

### Turn it off

Quit the lab. No installed camera component needs removal.

## Source

- [platform/2000D.110/module.c](../../platform/2000D.110/module.c)
- [vendor/ml/src/module.h](../../vendor/ml/src/module.h)
- [tools/check_arm.py](../../tools/check_arm.py)
- [tests/target.c](../../tests/target.c)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
