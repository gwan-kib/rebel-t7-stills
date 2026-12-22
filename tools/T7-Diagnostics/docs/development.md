# Build, verify and extend

## Structure and dependencies

The Windows x64 launcher and native COM clients are compiled C# using .NET Framework 4.x. The interface and reports run with the included CPython 3.13, Tk 8.6, Pillow 13.0.0, NumPy 2.3.5 and rawpy 0.25.1 with LibRaw 0.21.4. Licenses are retained in runtime, tcl and the package metadata. LibRaw is dynamically linked. Upstream projects include [LibRaw](https://github.com/LibRaw/LibRaw/tree/0.21.4), [rawpy](https://github.com/letmaik/rawpy), [Python](https://www.python.org/), [NumPy](https://numpy.org/) and [Pillow](https://python-pillow.org/). This is a private local distribution. Review the upstream license and source obligations before redistribution. No Canon developer components, user photos or proprietary firmware are packaged.

- Generate.cs imports the Windows PortableDeviceApi and PortableDeviceTypes type libraries. Unused wire and pointer signatures produce importer warnings. The device array and PROPVARIANT collection use explicit native wrappers. The self-test checks COM type conversion and read-only access key round trips without a camera.
- Reader.cs isolates WPD calls in a child process. It requests GENERIC_READ explicitly, filters the USB family and reads approved fields. Only the guided watch and existing-file picker enumerate files. An opaque token identifies the selected object. Only the requested object is streamed, using STGM_READ and a new PC file. Enumeration is linear in file count and capped at 30,000 objects. Transfers use 64 KiB blocks and a 128 MiB limit per still.
- Wia.cs uses WIA Automation and selected numeric properties only. Both Windows readers have host-side timeouts. The optional SDK snapshot has a 30-second process deadline. Live View and observation run on a dedicated worker with cooperative cancellation so restoration can run. A blocked third-party native call can delay cancellation. No hard termination of a live control session is attempted.
- camera.py handles filtering, identification, timeouts, read retries and host statistics. sdk.py is a narrow ctypes binding. Only explicitly started Live View may change the transient output route. Never use an SDK DLL from an untrusted source.
- photos.py reads local originals, allowlists numeric EXIF and Canon fields, and calls LibRaw. Work and decode memory scale with pixel count. reports.py creates a fixed archive, verifies bytes and publishes to a fresh name. app.py keeps UI updates on the Tk event loop.

## Windows PowerShell for maintainers

Run at the root of the extracted package. Normal users need only the EXE.

~~~powershell
.\build.ps1
.\bin\Reader.exe selftest
.\runtime\python.exe -I -B tests\test_all.py
.\runtime\python.exe -I -B src\app.py --check
~~~

Building needs the Windows .NET Framework 64-bit compiler and system WPD type libraries. No separate .NET SDK is required. The shipped runtime is ready. If recreating from source, use a 64-bit CPython 3.13 installation with Tcl/Tk and a clean environment containing the pinned dependencies. Run its python.exe with runtime.py from this directory to stage the runtime before building. The existing sibling stills venv is the fallback used by build.ps1. No global installation is changed.

## Test design

tests/fixture.py constructs a small uncompressed DNG with a known crop, Bayer sites, levels and WB. It is synthetic. tests/test_all.py covers the offline UI workflow, COM objects, WPD and WIA fixtures, Canon value decoding and output restoration, simulated sample creation, denial, interruption, missing dependencies, invalid packets, busy retries, timeout recovery, privacy, checksums and archives. Tests do not require or access a camera. Run the suite from an extracted copy to check portability.

## Version 2 regression checks

The first USB archive passed its manifest check. Its seven available fields included no exposure settings. A synthetic sparse-response test exercises the same field availability with different values and without importing a private archive. The new release separates general readings from shooting settings. It retains unavailable properties and explains version formatting problems without publishing unfiltered driver strings.

The existing-file picker and new-file watch use the same read-only stream. Only the picker asks the reader for a four-digit frame hint. A process-local report field binds later scans to the WPD identifier seen during collection. Every transfer checks this identifier, the token derived from the persistent object ID and name, and the expected size. These checks reduce accidental mismatches. They cannot distinguish content replaced under the same identifiers and size. No camera identity token is exported. Enumeration costs O(N) for N card objects. For K approved files the reader performs up to K additional scans, each bounded at 30,000 objects. It processes one image at a time.

Run the tests and launcher check on the unzipped build. To rebuild the portable ZIP run `.\runtime\python.exe -I -B package.py` from the project folder. The script refuses to overwrite an existing ZIP. It excludes generated caches and the Canon SDK, then verifies the archive and digest of every member.

## Version 2.1 checks

The offline reader verifies the fixed member list and recomputes all member hashes. It reconciles prefix snapshots from the same collection before counting transfers. A session uses the schema, mode, collection start and unchanged property and device records. Two different sample lists for the same session must agree up to the shorter list's length. The digest and session key stay private. An archive cannot grant hardware permissions.

ISO checks group by selection, source, model and format. Only the selection ordinal is added to the sample allowlist. The computed rectangle uses inclusive MakerNote endpoints. A decoder comparison requires data from the same CR2. Synthetic tests cover missing levels, mismatches, unchanging ISO, isolated selections, malformed ZIPs and prefixed Windows versions. Linux can run the portable tests with Python, Pillow, NumPy, Tk and rawpy. The Windows job also builds the native clients and checks COM, simulation, UI sizing and packaging.

## Further work

The picker transferred four JPEGs on one physical T7. Verify the CR2 path. Compare an original CR2/JPEG pair with independent ExifTool output. Check the target's SDK descriptors and preview routing before treating them as qualified. See remaining_blockers.md for the hardware questions.
