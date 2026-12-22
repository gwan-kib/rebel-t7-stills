# Native Windows desktop sources

These files preserve the local Windows adaptations of the stills desktop tools. The [Windows walkthrough](../docs/windows.md) remains the documented WSL build. The native helpers are a snapshot of the build used on one Windows x64 PC.

- The root `T7.cmd` launches `windows_menu.py` using the root virtual environment. Put a copy of `Start-T7.cmd` beside the `rebel-t7-stills` folder for an optional outer shortcut. The [quick start](../WINDOWS-START.txt) describes the prepared local distribution.
- Keep the three C wrappers and `win-native.py` here in source control. Copy all four into the ignored `build` directory before using the native build. The wrappers retain their paths relative to that directory. The native script takes the path to Zig 0.14.1's executable and expects its existing Windows CRT import library cache at `<zig executable directory>/../cache/o`. It writes objects beside that cache. A clean Zig installation may lack those libraries.
- The menu requires a local `.venv` with the project requirements and native programs in `build`. Sample previews and merge results are generated separately. Local virtual environments, compiled programs, photos and results are excluded.
- [T7 Diagnostics](../tools/T7-Diagnostics/README.md) is a separate program. The optional `Update-T7-Dev.cmd` is specific to the original private Windows 2.0 ZIP and the previous launcher hash. To use that updater, place it beside that ZIP and the extracted `T7-Diagnostics` folder. It checks the package digest, stages a copy, tests the launcher offline and backs up the previous Dev installation. A rebuild will normally have a different hash. The script does not update the camera.

## Verification

The installed Windows build passed 20 desktop tests and 227 host assertions. The menu started and exited. The separate collector passed 30 offline tests. The relative-path updater installed and rechecked the original package in a temporary directory. No native rebuild from a clean Windows checkout was attempted.
