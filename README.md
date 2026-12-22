# Rebel T7 Stills

**Canon EOS Rebel T7 / EOS 2000D / EOS 1500D / Kiss X90 · K432 · 0x432 · DIGIC 4+ · Canon 1.1.0 only.** The single build target is `2000D.110`.

**Do not install this build on a camera.** There is no verified Magic Lantern loader, install package or recovery procedure for this port. Leave the camera, its Canon firmware and cards unchanged. The ARM build is a research module. It refuses capture. Only the separate Windows reader has [physical USB observations](docs/2000D-110/usb-observations.md).

**Have a T7 Diagnostics ZIP?** [Check existing reports offline](tools/T7-Diagnostics/README.md#check-existing-reports-offline). The checker verifies each file, reconciles repeated exports and separates camera transfers from local photos. It cannot authorize camera controls.

**You can use the desktop tools now.** Work on copies of still photos. Inspect RAW exposure, try preview overlays, merge a focus stack, bracket or night sequence, or convert a suitable interleaved T7 CR2. Test the actual menu callbacks and capture logic with the simulator. No tether or private files are required.

## Where do I type the commands?

**On Windows, start with the [Windows walkthrough](docs/windows.md).** It takes you from PowerShell to your first preview in File Explorer. **On Linux, use a Bash terminal** and follow the quick start below. Native Windows and macOS builds are untested.

| Label above a block | Open this | How to recognize it |
|---|---|---|
| PowerShell | Windows Start → PowerShell | The prompt begins with `PS`. Use this window to install or launch Ubuntu |
| Bash | Ubuntu in WSL 2 on Windows, or a Linux terminal | The prompt usually ends in `$`. Run `python3`, `make` and Git here |
| T7 lab | The simulator you launch from Bash | The line beginning `T7 lab` appears. Type `show` or `set` here. Type `quit` to get back to Bash |

Run one line at a time. **Project folder** means the folder containing `Makefile`, `companion` and `docs`. The examples use `~/rebel-t7-stills` in your Linux home. None of these commands runs on your camera.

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

The [stills tests](https://github.com/gwan-kib/rebel-t7-stills/actions/runs/50522461508) exercise the desktop tools and simulated module. The [QEMU tests](https://github.com/gwan-kib/rebel-t7-stills/actions/runs/50522110099) run the two ARM programs on a generic Versatile/PB board. An [optional private experiment](docs/emulation.md) also reached Canon's GUI and image-playback task entries twice. That check runs Canon code alone. Physical controls, still capture and the ML handoff remain unverified. See [test details](docs/testing.md).

## Quick start

If you completed the [Windows walkthrough](docs/windows.md), you already have the samples. Skip to **Build and try the menu** below. On Linux, install the [prerequisites](docs/building.md) first. Use an x86-64 machine with Python 3.12.

### 1. Get the source once

**Bash · Linux or Ubuntu · start in any folder**

Choose this block if Git in this terminal can access the private repository. For a supplied ZIP or Git bundle, follow [archive setup](docs/installation.md) instead, then continue at step 2.

```bash
cd ~
git clone -b main https://github.com/gwan-kib/rebel-t7-stills.git
```

### 2. Install and build once

**Bash · Linux or Ubuntu · start in any folder**

After the second line, check that both filenames appear before continuing.

```bash
cd ~/rebel-t7-stills
ls Makefile requirements-dev.txt
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --only-binary=:all: -r requirements-dev.txt
make host
```

Check the [setup guide](docs/building.md) for alternative folders, offline installation and full tests.

### 3. Create your first pictures

**Bash · project folder · `.venv` active**

```bash
python3 -m companion examples build/samples
python3 -m companion batch build/samples/*.json -o build/results
python3 -m companion preview build/samples/focus-0.png --peak 48 --crop 1 -o build/preview.png
```

Open `build/preview.png` to see green edges and white thirds. Look in `build/results` for `focus.tif`, `hdr.tif` and `night.tif`. In Ubuntu on Windows run `explorer.exe .` from the project folder and open **build**. On Linux open the same folder in your file manager.

The examples use generated inputs. Skip the first line if you already have samples, and choose new output paths when repeating a command. Keep your own photos and finished work outside `build/`, which `make clean` removes. See [working with photos](docs/companion.md).

### Reopening the project later

**Bash · Linux or Ubuntu · start in any folder**

```bash
cd ~/rebel-t7-stills
source .venv/bin/activate
```

You only need these two lines in a new terminal after installation. On Windows, open Ubuntu first.

## Build and try the menu

**Bash · project folder · `.venv` active**

Launch the simulator. It prints a temporary folder for its output, then a line beginning `T7 lab`.

```bash
lab=$(mktemp -d)
sim="$PWD/build/stilllab"
printf '%s\n' "$lab"
(cd "$lab" && "$sim")
```

**T7 lab · same window · after the `T7 lab` line**

Enter the lines below. The simulator waits on a blank line between commands.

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

Expect `live.ppm` in the printed folder, simulated shots 1/2 and 2/2 and one restore. After `quit` you are back in the project folder. See the [lab guide](docs/README.md) for more controls.

### Optional development checks

**Bash · project folder · `.venv` active · after leaving the simulator**

```bash
make 2000D.110
make arm-test
make -j2 check
```

The full [test suite](docs/testing.md) includes the ARM checks. `build/2000D.110.o` has ARM code and unresolved ML imports. Neither it nor the two test ELFs is a boot file.

## How to install on my Rebel T7

1. Read the model on the body. If checking Canon settings, read the displayed firmware version in the existing Canon setup menu. Leave without starting an update. Stop if the model or exact version differs, or if you cannot confirm both.
2. Back up your photos independently and verify the copies. For any future validated release reserve a separate, expendable card. Leave it untouched for this revision.
3. Verify the **source** with the [installation guide](docs/installation.md) and run the desktop checks above. **Stop before copying anything to a card.** There is no supported card layout, first boot, physical menu shortcut or camera feature trial. No update file, boot flag utility, autoexec or loadable package is supplied.
4. For the low-risk exercise use `set CROP 1` and `live` in the lab. For normal camera use, keep using Canon as before. No persistent change has been made. Deleting files cannot be assumed to reverse a boot flag set by another project. Read [recovery and troubleshooting](docs/recovery.md) before acting on any existing modification.

## Project notes

Start with the [documentation index](docs/README.md), [architecture](docs/architecture.md), [emulation history](docs/emulation.md), [known issues](docs/known-issues.md), [assumptions](docs/assumptions.md) and [code provenance](docs/reuse.md). The port is independent of previous working directories. No ROM, personal photo or capture log belongs in this repository or CI.

Original code is GPL-2.0-or-later. Vendored components keep their own terms and notices. See [COPYING](COPYING) and [reuse](docs/reuse.md).
