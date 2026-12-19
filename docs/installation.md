# Installation and stopping point

**Desktop installation is available. Camera installation is blocked.** This revision is for offline work with `2000D.110`. It includes no signed update, bootloader, firmware payload, boot flag change, camera installer or known-good card image.

## Check the body without changing it

The supported research identity is Rebel T7, EOS 2000D, EOS 1500D or Kiss X90, K432, ID 0x432. Read the body marking. Read the firmware version shown in the existing Canon setup menu, without running the updater. The version must read 1.1.0. A T7i or a different version falls outside the project. Leave Canon firmware as installed. See [Canon T7 support and manuals](https://www.usa.canon.com/support/p/eos-rebel-t7) for the manufacturer's controls.

Copy photographs to independent storage and open a sample from each backup. Keep your normal card separate from any future test card. A spare card is a precaution for a future qualified build. This revision needs no card access.

## Verify the source

For a GitHub checkout use the [private main branch](https://github.com/gwan-kib/rebel-t7-stills/tree/main) and the [README commands](../README.md). Use `git rev-parse HEAD` and `git status --short` to check the revision and a clean working tree. Compare HEAD to the handoff revision if reproducing this exact build.

If you have the bundle, the ZIP and the accompanying checksums in the same folder, verify those files before extraction. From their parent directory run the following once.

```sh
sha256sum -c SHA256SUMS.txt
git clone -b main rebel-t7-stills.bundle rebel-t7-stills
cd rebel-t7-stills
git bundle verify ../rebel-t7-stills.bundle
git fsck --full
git rev-parse HEAD
git status --short
```

Compare HEAD with the delivered commit and expect no changes. The ZIP is a source snapshot without history. With just the ZIP compare its checksum separately, extract to an empty folder and follow [building](building.md). These checks detect file corruption. They cannot authenticate a camera package. No such package exists.

## What goes where

| Location | This revision |
|---|---|
| Desktop project directory | Source, virtual environment and generated files under `build/` |
| Temporary lab directory | Optional `t7still.cfg`, `live.ppm` and `review.ppm` |
| SD root, Canon image folders and firmware update location | Leave untouched |
| ML modules and settings | Upstream conventions are `ML/MODULES/` and by default `ML/SETTINGS/`. The descriptor name is `t7still`. No card layout is approved here |

**Stop here for the camera.** A relocatable object or test ELF cannot start Canon or supply missing ML services. Do not rename it, copy it onto the card, change a persistent setting or borrow startup files from another port. There is no verified first start, menu key, visible indicator, on-camera test or uninstall sequence. A successful ARM test does not change that.

## First safe trial on the desktop

From the built checkout run the following in a fresh directory. Read the printed path to find the preview.

```sh
lab=$(mktemp -d)
sim="$PWD/build/stilllab"
(cd "$lab" && printf '%s\n' 'set CROP 1' 'live' 'set CROP 0' 'quit' | "$sim")
printf '%s\n' "$lab/live.ppm"
```

The image should show a labelled grey test pattern with white thirds. Use [companion commands](companion.md) to try a real photo copy. If anything differs, stop and check [known issues](known-issues.md). For normal Canon use and pre-existing changes, see [recovery](recovery.md).
