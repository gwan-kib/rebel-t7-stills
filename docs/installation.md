# Installation and stopping point

**Desktop installation is available. Camera installation is blocked.** This revision is for offline work with `2000D.110`. It includes no signed update, bootloader, firmware payload, boot flag change, camera installer or known-good card image.

For the desktop, start with the [Windows guide](windows.md) or [Linux build guide](building.md). Camera identification below is for compatibility only. You can use the samples without the camera.

## Check the body without changing it

The supported research identity is Rebel T7, EOS 2000D, EOS 1500D or Kiss X90, K432, ID 0x432. Read the body marking. Read the firmware version shown in the existing Canon setup menu, without running the updater. The version must read 1.1.0. A T7i or a different version falls outside the project. Leave Canon firmware as installed. See [Canon T7 support and manuals](https://www.usa.canon.com/support/p/eos-rebel-t7) for the manufacturer's controls.

Copy photographs to independent storage and open a sample from each backup. Keep your normal card separate from any future test card. A spare card is a precaution for a future qualified build. This revision needs no card access.

## Verify the source

Choose **one** of the following. All commands run in **Bash** in Ubuntu on Windows or a Linux terminal. Each route puts the project at `~/rebel-t7-stills`. Preserve any existing checkout. The ZIP and bundle checksums apply only to the matching handoff archives.

### GitHub checkout

After cloning the [private main branch](https://github.com/gwan-kib/rebel-t7-stills/tree/main) using [the build guide](building.md), check the current revision.

**Bash · start in any folder · GitHub checkout**

```bash
cd ~/rebel-t7-stills
git rev-parse HEAD
git status --short
```

For the exact handoff, compare the first line to the supplied commit ID. On a fresh clone the second command should print nothing. GitHub may have newer commits later.

### Supplied ZIP or Git bundle

**Bash · start in any folder · archive users only**

```bash
mkdir -p ~/t7-downloads
cd ~/t7-downloads
```

With your file manager, copy `SHA256SUMS.txt` and your chosen archive into that folder. From Ubuntu on Windows, type `explorer.exe .` here to open it. Leave the original names unchanged. Run only the section matching your archive.

**Bash · `~/t7-downloads` · ZIP only**

```bash
grep '  rebel-t7-stills.zip$' SHA256SUMS.txt | sha256sum -c -
```

Continue only if it prints `rebel-t7-stills.zip: OK` and there is no existing `~/rebel-t7-stills` folder.

**Bash · `~/t7-downloads` · verified ZIP only**

```bash
unzip -n rebel-t7-stills.zip -d "$HOME"
cd ~/rebel-t7-stills
ls Makefile
```

The ZIP is a snapshot without Git history. Skip the bundle steps and proceed to step 3 of [building](building.md).

**Bash · `~/t7-downloads` · Git bundle only**

```bash
grep '  rebel-t7-stills.bundle$' SHA256SUMS.txt | sha256sum -c -
```

Continue only if it prints `rebel-t7-stills.bundle: OK` and there is no existing `~/rebel-t7-stills` folder.

**Bash · `~/t7-downloads` · verified Git bundle only**

```bash
git clone -b main rebel-t7-stills.bundle ~/rebel-t7-stills
cd ~/rebel-t7-stills
git bundle verify ~/t7-downloads/rebel-t7-stills.bundle
git fsck --full
git rev-parse HEAD
git status --short
```

Compare HEAD with the delivered commit. Expect no reported changes. Continue to step 3 of [building](building.md). These checks detect file corruption. They cannot authenticate a camera package. No such package exists.

## What goes where

| Location | This revision |
|---|---|
| Desktop project directory | Source, virtual environment and generated files under `build/` |
| Temporary lab directory | Optional `t7still.cfg`, `live.ppm` and `review.ppm` |
| SD root, Canon image folders and firmware update location | Leave untouched |
| ML modules and settings | Upstream conventions are `ML/MODULES/` and by default `ML/SETTINGS/`. The descriptor name is `t7still`. No card layout is approved here |

**Stop here for the camera.** A relocatable object or test ELF cannot start Canon or supply missing ML services. Do not rename it, copy it onto the card, change a persistent setting or borrow startup files from another port. There is no verified first start, menu key, visible indicator, on-camera test or uninstall sequence. A successful ARM test does not change that.

## First safe trial on the desktop

**Bash · project folder · after `make host`**

This block sends commands to the simulator for you. It creates a temporary directory and prints the full path of the preview.

```bash
lab=$(mktemp -d)
sim="$PWD/build/stilllab"
(cd "$lab" && printf '%s\n' 'set CROP 1' 'live' 'set CROP 0' 'quit' | "$sim")
printf '%s\n' "$lab/live.ppm"
```

The image should show a labelled grey test pattern with white thirds. Use [companion commands](companion.md) to try a real photo copy. If anything differs, stop and check [known issues](known-issues.md). For normal Canon use and pre-existing changes, see [recovery](recovery.md).
