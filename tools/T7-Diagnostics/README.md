# T7 USB Diagnostics for Windows x64

For Canon EOS Rebel T7, EOS 2000D, EOS 1500D and EOS Kiss X90. The firmware target is 1.1.0. Keep the installed Canon version. This program runs entirely on the PC and never installs anything on the camera.

## Building from this repository

The Git checkout contains source only. The instructions below for running the EXE apply to a built copy. For physical test results see [USB observations](../../docs/2000D-110/usb-observations.md).

On Windows x64, use a clean Python 3.13 environment with Tcl/Tk, NumPy 2.3.5, Pillow 13.0.0 and rawpy 0.25.1. From this directory, run that environment's Python with `runtime.py` to stage the local runtime. Then run `.\build.ps1` in PowerShell and follow the [verification guide](docs/development.md). The runtime, generated COM assemblies, launcher binaries and optional Canon SDK stay outside Git. Keep the collector separate from firmware builds.

## Start here

1. Keep this folder together. If you received a ZIP, extract it first. Open **T7-Diagnostics.exe**. No terminal or administrator rights are required for normal use. The local build is unsigned.
2. Try **Simulation** first if you want. Click **Collect All Available Data**, then **Guided Photography Tests** and **Live View Diagnostics**. The simulator uses synthetic data and makes no camera calls. Turn Simulation off to clear the displayed results.
3. Charge the battery, close EOS Utility, Photos and camera windows, and check that Wi-Fi/NFC is disabled on the camera. With power off, connect the camera's DIGITAL port directly to the PC with a data-capable USB cable, then turn it on in a still-photo mode. Connect just one camera.
4. Wait for the USB identifier and click **Collect All Available Data** once. This reads device and settings information. It does not scan photo contents or press the shutter. A failure in an optional reader is listed in the report. Missing firmware means the driver did not identify it. Check the camera menu and keep 1.1.0 unchanged.
5. Click **Open latest report** for the HTML summary or **Open results folder** for the ZIP next to its matching folder. Each successful step creates a new report. **Export Results** makes another snapshot. Use the most recent ZIP. A new collection starts a new session.
6. For a desktop icon, double-click **Create-Desktop-Shortcut.cmd** after choosing the permanent folder. It leaves any existing shortcut alone.

Reports are under `%LOCALAPPDATA%\T7-Diagnostics\USB`. SIMULATION and LOCAL have separate folders. No network calls or uploads are made. A shareable ZIP contains no photographs, user paths, serial numbers, owner fields, GPS fields or original capture dates. It does include UTC run times, hardware model, lens designation where known, numeric exposure details and relative sample intervals. Review before sharing. **Private photo ZIP** creates an unencrypted archive containing the selected original files and their private metadata under PRIVATE. Never share that archive by mistake.

## Getting more than battery and storage readings

Windows may identify your Rebel T7 while exposing no shooting settings or firmware. A count of seven readings can include two battery readings and no exposure data. Open **Properties** and check **Available only**. The header counts shooting settings separately. The device detection indicator is current, while the identity next to it describes the last collection.

1. After collection, open **Guided Photography Tests** and choose **RAW and JPEG**.
2. Click **Choose existing USB stills**. This lists eligible photos and sizes on the card without transferring photo contents. Standard Canon frame numbers appear only in the selection window. A dash means the filename did not follow that pattern. The numbers can repeat across folders.
3. Hold Ctrl to select a CR2 and JPEG from the same exposure, then click **Read selected stills**. One original is useful too. Pick up to 12 stills per batch. If the files are hard to identify or the camera does not expose stable file IDs, use **Choose local stills** with copies you recognize.
4. Click **Open latest report**. Review the file firmware, exposure values, RAW clipping counts and any warnings. The new ZIP includes your earlier collection and approved sample measurements. File tags cannot unlock Live View or establish the camera's current firmware.

The card reader checks the USB device identifier, camera model, persistent file identifier and file size. It reads only approved files, each up to 128 MiB, into temporary PC storage. Leave the card in place and wait for the camera to finish saving. If the device changes, collect again. No SDK is required for this workflow.

## Optional tests

- **Guided Photography Tests** offers 13 scenarios. Choose one, read its instructions and select **Watch USB for new stills**. Wait for Ready. Press the physical shutter yourself. The app asks before reading each new file, copies it to a temporary PC folder, analyses the unmodified bytes and discards the temporary copy. Only the first detected batch of up to 12 files is offered per watch. Start another watch for the next batch. A large card can take time to index. No photos are removed from the camera.
- Some cameras prevent manual shooting while tethered. In that case, stop the watch, wait for card activity to finish, disconnect and photograph normally. Import copies with Windows or EOS Utility, close it and select **Choose local stills**. File-only analysis can run without a connected camera. Keep the original CR2 and matching JPEG. Files imported into a USB report are sample evidence only.
- **Observe settings** polls Canon properties for 15 seconds. You can change an exposure setting or half-press the shutter manually. Timing describes when the PC saw a change. No remote capture, autofocus commands or automated settings changes are implemented.
- **Live View Diagnostics** accepts 1–60 seconds. It temporarily requests the PC preview route, then restores and checks the previous route, including after Cancel. Keep the camera connected until the status is final. If restoration cannot be confirmed, inspect the camera, stop Live View and power it off normally. A single private JPEG is saved only when selected. It stays outside the report. There is no audio or video recording.

## Optional Canon SDK

Windows WPD and WIA readers run without a Canon developer kit. For Canon-specific reads, repeated observation and real previews, obtain a licensed **EDSDK 13.x Windows x64** runtime through [Canon Developer Community](https://developercommunity.usa.canon.com/). Use the files supplied for your application by Canon. Place the complete matched x64 runtime under a new **CanonSDK** folder beside the launcher so that **CanonSDK\EDSDK.dll** exists. Restart and collect. Do not copy DLLs out of EOS Utility or other Canon applications. The adapter targets 13.x and has not been qualified on the physical T7. The live tests also require a fresh SDK model and firmware match. No SDK is distributed here.

## Troubleshooting

| Symptom | Next step |
| --- | --- |
| No T7 | Verify the USB data cable, direct port and camera power. Close import tools. Check whether Windows sees a portable camera. Reconnect. Leave drivers unchanged. |
| Access denied or busy | Close competing apps and retry after writing finishes. WIA may be unavailable under restricted accounts. WPD data can still be useful. |
| Model or firmware unknown | The USB identifier is a family hint. Check the menu. A manual statement cannot unlock the live controls. |
| No frames | Check the licensed SDK and camera Live View availability. Keep the camera in stills mode. |
| Missing file, runtime or damaged folder | Extract the full portable package again. Launch the EXE inside that folder. |
| Report absent | Check local free space and permissions. A cancelled or failed step leaves the previous report available. |

See [the diagnostic matrix](docs/diagnostics.md), [research sources](docs/public_research.md), [open hardware questions](docs/remaining_blockers.md) and [developer guide](docs/development.md). The project is independent of both firmware repositories.

## Check existing reports offline

Version 2.1 can check original version 1, 2.0 and 2.1 diagnostic exports. It uses the Python standard library. The reports stay on your PC. From the extracted diagnostic folder in PowerShell, run the following with the paths of the snapshots you have.

~~~powershell
.\runtime\python.exe -I -B src\audit.py "C:\Reports\first.zip" "C:\Reports\later.zip"
~~~

From a source checkout, use `python -I -B src/audit.py` followed by the ZIP paths. The checker reads the fixed set of report members in memory. It rejects duplicate entries, unexpected files, hash mismatches, inconsistent counts and conflicting sample histories. These checks detect changes and cannot prove the origin of a file. The archive size limit is 64 MiB with at most 16 MiB per member.

Each session has its own results. The checker counts approved USB transfers separately from local photos, labels ambiguous versions and never enables controls. A new report shows any ISO values still missing and warns if aperture, shutter or image dimensions changed. Earlier reports lack selection numbers. Their ISO results remain descriptive. The sensor comparison uses the MakerNote and decoder for the same CR2 only.
