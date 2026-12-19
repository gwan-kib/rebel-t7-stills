# Preferences and card settings

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed.

Keep a useful combination of overlays or timing options between lab sessions without resuming a sequence.

## Controls and defaults

`save` writes `t7still.cfg` in the current lab directory. Start the lab in that same directory to read it. Each `t7.ID = integer` follows the range and step shown in the relevant guide. Missing file means defaults. No save is automatic in the lab.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set CROP 2
set PERIOD 8
set PROGRAM 1
save
show
quit
```

**Bash · project folder · same terminal as the first session**

Use the existing `$lab` and `$sim` variables from the launch steps. This reopens the folder containing your saved `t7still.cfg`.

```bash
(cd "$lab" && "$sim")
```

**T7 lab · reopened session**

Type `show`, then `quit`. Expect square guides and an 8-second interval with no spontaneous release.

## How it works

Upstream ML module configuration descriptors point to all 23 preferences. No clock, group state or armed bit is persisted. The host validates a temporary set before applying it and writes an exclusive temporary file before renaming it over its previous lab config. The target delegates storage to the absent ML host.

O(23) values on save and fixed working space. Under 1 KiB of text for normal values. Actual card write time and atomicity are unknown.

## Evidence and limitations

Host tests save, reload and render using persisted values, reject negative periods and invalid HDR counts and confirm no armed state. Both C builds check descriptor pointers and boundary values.

A leftover `t7still.new`, read-only folder or full disk can prevent saving. Use a new local directory and preserve any broken file separately. No real card persistence was exercised.

### Turn it off

Enter `reset` then `save` when idle. A separate empty directory also starts with defaults.

## Source

- [core/settings.c](../../core/settings.c)
- [core/options.inc](../../core/options.inc)
- [platform/2000D.110/module.c](../../platform/2000D.110/module.c)
- [tools/stilllab.c](../../tools/stilllab.c)
- [tests/test_lab.py](../../tests/test_lab.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
