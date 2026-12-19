# Rebel T7 Stills

**Canon EOS Rebel T7 / EOS 2000D / EOS 1500D / Kiss X90 · K432 · 0x432 · DIGIC 4+ · Canon 1.1.0 only.** The single build target is `2000D.110`.

**Do not install this build on a camera.** There is no verified startup path, install package or recovery procedure for this port. Leave the camera, its Canon firmware and cards unchanged. The ARM build is a research module. It refuses capture. There has been no physical test.

**You can use the desktop tools now.** Work on copies of still photos. Inspect RAW exposure, try preview overlays, merge a focus stack, bracket or night sequence, or convert a suitable interleaved T7 CR2. Test the actual menu callbacks and capture logic with the simulator. No tether or private files are required.

## What works

Every camera entry below is implemented in source and exercised with simulated services. None is enabled on hardware. See the [evidence by feature](docs/status.md) for the missing connections.

| Feature and controls | Module and simulator | Desktop processing |
|---|---|---|
| [Menu](docs/features/menu.md), [buttons](docs/features/buttons.md), [modules](docs/features/modules.md), [settings](docs/features/settings.md) | Still tab, help, warnings, pass-through keys and ML API 8 settings | Interactive lab and local config file |
| [ISO and shutter](docs/features/exposure.md) | Manual and metered events, unknown-value handling | Lab readout |
| [RAW histogram](docs/features/raw-histogram.md) and [RAW clipping](docs/features/raw-clipping.md) | Review-only analysis on supplied sensor samples | `review` exports PNG and RGB counts from CR2 |
| [Peaking](docs/features/peaking.md), [highlight](docs/features/highlight-zebras.md) and [shadow zebras](docs/features/shadow-zebras.md) | Separate Live View display layer | `preview` on rendered images |
| [False colour](docs/features/false-colour.md) and [cropmarks](docs/features/cropmarks.md) | Labelled key and three guides | Combine in a preview PNG |
| [Intervalometer](docs/features/intervalometer.md), [motion](docs/features/motion.md), [trap focus](docs/features/trap-focus.md) | Timers, thresholds, confirmation edges, cancel and restore | Synthetic events only |
| [Focus stacking](docs/features/focus-stack.md) | Step, settle, group and cancel | `focus` aligns and blends sharp regions |
| [Dual ISO](docs/features/dual-iso.md) and [CR2 to DNG](docs/features/conversion.md) | One-shot eligibility and recovery ISO selection. No sensor writes | Adapted ML `cr2hdr`, known-pattern colour tests, no authentic T7 Dual ISO validation |
| [Automatic HDR](docs/features/hdr.md) and [night mode](docs/features/night.md) | Bracket and burst requests | Alignment, movement rejection, highlight recovery or denoising |
| [Diagnostics](docs/features/diagnostics.md) and [temperature](docs/features/temperature.md) | Memory, timing, error and sensor status | Synthetic telemetry and host benchmarks |

The [stills tests](https://github.com/gwan-kib/rebel-t7-stills/actions/runs/50522461508) exercise the desktop tools and simulated module. The [QEMU tests](https://github.com/gwan-kib/rebel-t7-stills/actions/runs/50522110099) run the two ARM programs on a generic Versatile/PB board. Canon startup, physical controls and image capture remain unverified. See [test details](docs/testing.md).

## Quick start

Use a little-endian x86-64 Linux desktop with Python 3.12, venv, pip, GCC, GNU make, Bash, coreutils and Git. Clone the private repository using your authenticated Git client. For the offline bundle, replace the first command with `git clone -b main rebel-t7-stills.bundle rebel-t7-stills`. With the source ZIP, extract it to an empty folder and start at `cd`.

```sh
git clone -b main https://github.com/gwan-kib/rebel-t7-stills.git
cd rebel-t7-stills
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --only-binary=:all: -r requirements-dev.txt
make -j2 check
python3 -m companion examples build/samples
python3 -m companion batch build/samples/*.json -o build/results
python3 -m companion preview build/samples/focus-0.png --peak 48 --crop 1 -o build/preview.png
```

Look for `focus.tif`, `hdr.tif` and `night.tif` in `build/results`. Each includes a JSON report. The preview should show green edges and white thirds. Use fresh output paths on subsequent runs. Keep your own photos and results outside `build/`, which `make clean` removes.

See [offline setup](docs/building.md) for a wheel cache, [working with photos](docs/companion.md) for examples, and [testing](docs/testing.md) for interpretation.

## Build and try the menu

```sh
make host
make 2000D.110
make arm-test
sim="$PWD/build/stilllab"
(cd "$(mktemp -d)" && "$sim")
```

At the lab prompt type these lines. The process uses simulated inputs. A directory containing prior settings will load them at startup.

```lab
show
set EXPO 1
set CROP 1
live
set PROGRAM 1
set COUNT 2
run
tick 5000
quit
```

Expect `live.ppm` in the temporary directory, then simulated shots 1/2 and 2/2 and one restore. `build/2000D.110.o` has ARM code and unresolved ML imports. Neither it nor the two test ELFs is a boot file.

## How to install on my Rebel T7

1. Read the model on the body. If checking Canon settings, read the displayed firmware version in the existing Canon setup menu. Leave without starting an update. Stop if the model or exact version differs, or if you cannot confirm both.
2. Back up your photos independently and verify the copies. For any future validated release reserve a separate, expendable card. Leave it untouched for this revision.
3. Verify the **source** with the [installation guide](docs/installation.md) and run the desktop checks above. **Stop before copying anything to a card.** There is no supported card layout, first boot, physical menu shortcut or camera feature trial. No update file, boot flag utility, autoexec or loadable package is supplied.
4. For the low-risk exercise use `set CROP 1` and `live` in the lab. For normal camera use, keep using Canon as before. No persistent change has been made. Deleting files cannot be assumed to reverse a boot flag set by another project. Read [recovery and troubleshooting](docs/recovery.md) before acting on any existing modification.

## Project notes

Start with the [documentation index](docs/README.md), [architecture](docs/architecture.md), [emulation history](docs/emulation.md), [known issues](docs/known-issues.md), [assumptions](docs/assumptions.md) and [code provenance](docs/reuse.md). The port is independent of previous working directories. No ROM, personal photo or capture log belongs in this repository or CI.

Original code is GPL-2.0-or-later. Vendored components keep their own terms and notices. See [COPYING](COPYING) and [reuse](docs/reuse.md).
