# Rebel T7 Stills guides

**2000D.110 only. Camera installation is blocked.** Use the [owner README](../README.md) first. You can work with local photo copies and try the complete simulated menu. Everything under [feature status](status.md) separates the desktop, the ARM module and the unresolved camera integration.

## Start here

- [Build and offline setup](building.md) · [Installation stopping point](installation.md) · [Normal operation and recovery](recovery.md)
- [Companion commands and group format](companion.md) · [Lens requirements](supported-lenses.md) · [Known issues](known-issues.md)
- [Architecture](architecture.md) · [Emulation and startup evidence](emulation.md) · [Automated tests and timings](testing.md)
- [Assumptions](assumptions.md) · [Reuse, revisions and licences](reuse.md)

## Desktop menu lab

Run these commands in the built checkout. Each feature example assumes a separate empty directory. Note the path printed for your output.

```sh
lab=$(mktemp -d)
sim="$PWD/build/stilllab"
printf '%s\n' "$lab"
(cd "$lab" && "$sim")
```

| Command | Effect |
|---|---|
| `show` | Render the Still menu with current switches, limits expressed in help where applicable and warnings |
| `set ID number` | Use the same selector callbacks as the module. Uppercase IDs match [the option table](../core/options.inc) |
| `reset` or `save` | Reset preferences in memory or write the lab preferences in this directory |
| `live` or `review` | Render a new `live.ppm` or `review.ppm` while idle. Output names cannot already exist |
| `run` | Start the selected program and evaluate the first tick at once |
| `tick 300` | Advance the clock 300 ms and poll once. No real-time waiting or catch-up |
| `scene 90` | Change preview brightness by a synthetic wrapping offset in 0–255 |
| `focus 1` or `focus 0` | Set or clear simulated confirmation for the next tick |
| `lens 1` or `lens 0` | Provide or withdraw simulated drive and confirmation |
| `cancel` or `quit` | Request cancellation or close the lab, restoring a pending sequence |

The lab uses generated data. It prints shot requests without taking photos. No camera or card is accessed. The examples in the feature pages are checked against this lab. Separate desktop commands operate on files.

## Individual features

- [Magic Lantern Still menu](features/menu.md)
- [Button handling and cancellation](features/buttons.md)
- [Module loading and unloading](features/modules.md)
- [Preferences and card settings](features/settings.md)
- [ISO and shutter tracking](features/exposure.md)
- [RAW histogram](features/raw-histogram.md)
- [RAW clipping warnings](features/raw-clipping.md)
- [Focus peaking](features/peaking.md)
- [Highlight zebras](features/highlight-zebras.md)
- [Shadow zebras](features/shadow-zebras.md)
- [False colour and legend](features/false-colour.md)
- [Cropmarks](features/cropmarks.md)
- [Intervalometer](features/intervalometer.md)
- [Motion detection](features/motion.md)
- [Trap focus](features/trap-focus.md)
- [Focus stacking](features/focus-stack.md)
- [Single-shot Dual ISO](features/dual-iso.md)
- [T7 Dual ISO CR2 to DNG](features/conversion.md)
- [Automatic HDR bracket and merge](features/hdr.md)
- [Computational night mode](features/night.md)
- [Memory, timing and error diagnostics](features/diagnostics.md)
- [Temperature and thermal stop](features/temperature.md)
