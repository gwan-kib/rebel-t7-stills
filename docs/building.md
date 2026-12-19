# Building on a desktop

The reference environment is x86-64 Debian 13, CPython 3.12.16, GCC 14.2 and GNU make. A Linux filesystem supporting hard links is required for publishing processed outputs. Use a local development directory, never a memory card. Native Windows, macOS and other Python ABIs have not been qualified.

## Install

Install the platform equivalents of Git, Bash, coreutils, build-essential (including GNU make), Python 3.12 with venv and pip. GCC must support AddressSanitizer and UndefinedBehaviorSanitizer for the full checks. Use [requirements.txt](../requirements.txt) for desktop processing or [requirements-dev.txt](../requirements-dev.txt) for everything. Development includes the runtime pins plus Zig's bundled cross compiler, Unicorn, pyelftools and imagecodecs. The latter encodes synthetic lossless JPEG test data.

From the project root, one online setup is sufficient.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --only-binary=:all: -r requirements-dev.txt
python3 -m pip check
make host
python3 -m companion --help
```

## Fully offline installation

On a connected machine with matching OS, Python, CPU and compatible glibc, stage the wheels once. The Linux test cache was about 176 MiB. Dependencies are separate from the source archive.

```sh
python3 -m pip download --only-binary=:all: -r requirements-dev.txt -d ../wheels
```

Transfer the project and the sibling `wheels` directory to the offline machine. In the project root run the following. For companion-only installation use `requirements.txt` in both commands and run `make host` in place of `make -j2 check`.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install --no-index --find-links ../wheels -r requirements-dev.txt
python3 -m pip check
timeout 360 make -j2 check
```

If pip reports a missing distribution, check the platform tags and Python version on both machines before re-staging. If Zig cannot write a cache, set `ZIG_GLOBAL_CACHE_DIR` to a writable local directory. Run from the repository root with the venv active. No prior ML source tree, camera or ROM is needed.

## Build products

| Command | Result |
|---|---|
| `make host` | Native `build/stilllab`, `build/render`, `build/cr2hdr` and `build/contracts` |
| `make 2000D.110` | Relocatable ARM946E-S `build/2000D.110.o`, built from the target adapter and portable C. The Makefile fixes this target |
| `make arm-test` | Audit target imports, link it against four substitutes, then execute that harness and a separate simulation image with Unicorn |
| `make qemu-test` | Optional debugger and ARM tests using the absolute path in `QEMU_DEBUGGER_TEST_BINARY`. See [emulation](emulation.md) |
| `make -j2 check` | Public evidence, contracts, desktop, documentation and sanitizer checks, including the cross-build |
| `make examples-test` | Run every documented desktop processing command in an isolated temporary directory and check input hashes |
| `make bench` | Host-only overlay CPU times |
| `make bench-photos` | Optional high-memory 24 MP test with temporary files. Allow at least 5 GiB free RAM and 2 GiB temporary disk |
| `make clean` | Removes the whole generated `build` directory, including any examples and results there |

The [Makefile](../Makefile) uses Zig 0.14.1 as a freestanding ARM EABI compiler. No substitute camera is built. The assembly and runtime needed for Canon startup are unresolved. There is no packaging target. To repeat the checks on an independent checkout, clone the bundle into another empty directory and repeat the offline block. See [testing](testing.md) for the distinction between test and deployment binaries.
