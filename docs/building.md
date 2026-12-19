# Building on a desktop

The reference environment is x86-64 Debian 13, CPython 3.12.16, GCC 14.2 and GNU make. A Linux filesystem supporting hard links is required for publishing processed outputs. Use a local development directory, never a memory card. Native Windows, macOS and other Python ABIs have not been qualified.

**Windows users** can follow the [PowerShell and Ubuntu walkthrough](windows.md) from beginning to end. This page uses **Bash** in Ubuntu on Windows or in a Linux terminal. If PowerShell shows `PS C:\...>`, open Ubuntu first. If the simulator is running, enter `quit`.

## 1. Check the tools

**Bash · Ubuntu 24.04 · any folder · one-time setup**

```bash
sudo apt update
sudo apt install build-essential git python3 python3-venv python3-pip libgomp1 unzip
python3 --version
uname -m
```

Expect Python 3.12 and `x86_64`. Other Linux distributions need the equivalents of the packages above, Bash, coreutils and GCC with AddressSanitizer and UndefinedBehaviorSanitizer for the full tests. Only the system package installation uses `sudo`.

## 2. Find the project folder

Choose one source. Follow [archive verification and extraction](installation.md) for the supplied ZIP or Git bundle. If Git in this Bash terminal can access the private repository, you can clone it instead.

**Bash · any folder · GitHub option only**

```bash
cd ~
git clone -b main https://github.com/gwan-kib/rebel-t7-stills.git
```

**Bash · any folder · all source options**

```bash
cd ~/rebel-t7-stills
pwd
ls Makefile companion requirements-dev.txt
```

If you chose another location, replace `~/rebel-t7-stills` with that path throughout these guides. Use quotes around paths containing spaces, for example `cd "$HOME/My Projects/rebel-t7-stills"`. Stop if `Makefile` is missing. Do not run the build from inside `docs`, `build` or `companion`.

## 3. Install Python packages and build

Choose **one** installation route. Use [requirements-dev.txt](../requirements-dev.txt) for all examples, tests and ARM builds. It includes the runtime packages, Zig's cross compiler, Unicorn, pyelftools and imagecodecs. For just the desktop processing tools and menu simulator, replace `requirements-dev.txt` with [requirements.txt](../requirements.txt). Generating synthetic CR2 files requires the development packages.

### Online setup

**Bash · project folder · first setup**

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --only-binary=:all: -r requirements-dev.txt
python3 -m pip check
make host
python3 -m companion --help
```

Look for `No broken requirements found` and the list of companion commands. Continue with [your first batch](companion.md) or the [menu lab](README.md).

### Fully offline installation

First stage the packages on a connected Linux machine with the same Python version, CPU and compatible glibc. On Windows use Ubuntu for this step so you download Linux wheels. The Linux test cache was about 176 MiB. The source archive does not include these files.

**Bash · connected machine · project folder**

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip download --only-binary=:all: -r requirements-dev.txt -d ../wheels
```

Transfer a clean copy of the project and the sibling `wheels` folder. Leave `.venv` behind. On the offline machine, you should have `~/rebel-t7-stills` and `~/wheels`. Install the system tools from step 1 before going offline. For a desktop-only installation use `requirements.txt` on both machines and run `make host` in place of `make -j2 check`.

**Bash · offline machine · start in any folder**

```bash
cd ~/rebel-t7-stills
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --no-index --find-links ../wheels -r requirements-dev.txt
python3 -m pip check
timeout 360 make -j2 check
```

If pip reports a missing distribution, check the platform tags and Python version on both machines before re-staging. If Zig cannot write a cache, set `ZIG_GLOBAL_CACHE_DIR` to a writable local directory. No prior ML checkout, camera or ROM is needed.

## 4. Resume in a new terminal

**Bash · start in any folder · after installation**

```bash
cd ~/rebel-t7-stills
source .venv/bin/activate
command -v python3
```

The displayed path should end with `/rebel-t7-stills/.venv/bin/python3`. Run the commands below from here. You can leave the environment with `deactivate`.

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
