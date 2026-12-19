# Windows quick start

Use this page to make a preview and three sample photos on a Windows PC. Leave your camera disconnected and its card alone. The project uses Linux build tools. **PowerShell starts Ubuntu. Ubuntu runs the project.** The simulator then accepts its own commands in the same window.

This route is for an x64 PC with Windows 11 or Windows 10 build 19041 or later. It uses Windows Subsystem for Linux (WSL 2) with Ubuntu 24.04 and Python 3.12. The project has passed tests on Linux. The Windows and WSL steps are based on the [Microsoft installation guide](https://learn.microsoft.com/en-us/windows/wsl/install) and [Ubuntu instructions](https://ubuntu.com/wsl/docs/latest/howto/install-ubuntu-wsl2/). They have not been run on a Windows PC here.

| What you see | Where you are | What belongs here |
|---|---|---|
| A prompt like `PS C:\Users\Sam>` | Windows PowerShell | `wsl.exe` commands |
| A prompt like `sam@pc:~$` or `(.venv) sam@pc:~/rebel-t7-stills$` | Ubuntu Bash | `cd`, `sudo`, `python3`, `make` and `explorer.exe .` |
| A line starting with `T7 lab` followed by a blank line | Simulator running inside Ubuntu | `show`, `set`, `live`, `run`, `tick` and `quit` |

Copy only the code blocks. Run one line at a time and press Enter. If a command fails, stop at that line and check the troubleshooting table below. Prompt text and the example name Sam are only visual cues.

## 1. Check whether Ubuntu is installed

**PowerShell · any folder · regular window**

In Windows, open **Start**, search for **PowerShell** and open it. Windows Terminal also works with a PowerShell tab.

```powershell
wsl.exe --list --verbose
```

If you see `Ubuntu-24.04` with version `2`, skip to step 3. A stopped distribution is fine. If you already have Ubuntu 24.04 under another name, use the exact name shown in the NAME column whenever you launch it. If WSL or Ubuntu is missing, continue with step 2.

## 2. Install Ubuntu once, if missing

**PowerShell · any folder · Run as administrator**

Close the previous window. Right-click **PowerShell** in Start, select **Run as administrator** and accept the Windows prompt. This step installs software on the computer and needs internet access.

```powershell
wsl.exe --install -d Ubuntu-24.04
```

Restart Windows if requested. On the first Ubuntu launch, create a Linux username and password when prompted. Password typing is invisible. If Ubuntu opens during installation, finish its prompts. Close the administrator window before continuing. Existing WSL users with a version 1 distribution can consult [Microsoft's WSL version guide](https://learn.microsoft.com/en-us/windows/wsl/basic-commands) before changing anything.

## 3. Open Ubuntu

**PowerShell · any folder · regular window**

```powershell
wsl.exe -d Ubuntu-24.04
```

Wait until you see a Linux prompt ending in `$`. You can also open **Ubuntu 24.04** directly from Start. The window may still be titled PowerShell. The prompt tells you which commands it accepts.

## 4. Install the Linux tools once

**Bash · Ubuntu · start in any folder**

```bash
cd ~
sudo apt update
sudo apt install build-essential git python3 python3-venv python3-pip libgomp1 unzip
python3 --version
uname -m
```

For `sudo`, use your Ubuntu password. Confirm the package installation if prompted. Look for `Python 3.12.x` and `x86_64`. If they differ, check the Ubuntu version before continuing. The symbol `~` means your Linux home folder.

## 5. Put the project in your Linux home folder

Choose **one** source below. If you already have a built checkout and are in Bash, skip to the Bash block in step 8. If you already have the source folder but have never built it, skip to step 6. Do not extract over an existing project.

### Option A · Downloaded source ZIP

Use the supplied `rebel-t7-stills.zip` and matching `SHA256SUMS.txt`. Keep the ZIP compressed. A GitHub **Download ZIP** archive has a different name, folder and checksum.

**Bash · Ubuntu · start in any folder**

```bash
mkdir -p ~/t7-downloads
cd ~/t7-downloads
explorer.exe .
```

**Windows File Explorer** opens the Linux download folder. Copy the two files from your Windows Downloads folder into that window. Return to the Ubuntu terminal. [Microsoft's file guide](https://learn.microsoft.com/en-us/windows/wsl/filesystems) explains the two filesystems.

**Bash · Ubuntu · `~/t7-downloads`**

```bash
grep '  rebel-t7-stills.zip$' SHA256SUMS.txt | sha256sum -c -
```

Continue only if you see `rebel-t7-stills.zip: OK`. If the folder `~/rebel-t7-stills` already exists, stop and use that checkout or an empty destination.

**Bash · Ubuntu · `~/t7-downloads`**

```bash
unzip -n rebel-t7-stills.zip -d "$HOME"
```

### Option B · Private GitHub repository

**Bash · Ubuntu · start in any folder**

Use this option if Git in Ubuntu already has access to the private repository. Signing into GitHub in your Windows browser alone may be insufficient. The supplied ZIP works without Git authentication.

```bash
cd ~
git clone -b main https://github.com/gwan-kib/rebel-t7-stills.git
```

For the offline Git bundle, use the [bundle instructions](installation.md) instead of options A and B. All routes use the same project folder below.

## 6. Build the desktop tools

**Bash · Ubuntu · start in any folder**

```bash
cd ~/rebel-t7-stills
pwd
ls Makefile requirements-dev.txt
```

You should see a path ending in `/rebel-t7-stills` and both filenames. This is the **project folder**. Stay here for all build and photo commands.

**Bash · Ubuntu · `~/rebel-t7-stills` · first setup**

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --only-binary=:all: -r requirements-dev.txt
python3 -m pip check
make host
python3 -m companion --help
```

The prompt usually gains `(.venv)`. Expect a list including `preview`, `review`, `convert` and `batch`. For the complete development checks use [testing](testing.md). For a setup with a local wheel cache use [offline installation](building.md).

## 7. Make your first preview

**Bash · Ubuntu · `~/rebel-t7-stills` · `.venv` active**

Run these examples once with fresh output paths. They generate samples, so you do not need personal photos.

```bash
python3 -m companion examples build/samples
python3 -m companion batch build/samples/*.json -o build/results
python3 -m companion preview build/samples/focus-0.png --peak 48 --crop 1 -o build/preview.png
explorer.exe .
```

In File Explorer open **build → preview.png**. Look for green outlines and a white thirds grid. Open **build → results** for `focus.tif`, `hdr.tif` and `night.tif`. Keep personal photos and finished work outside `build`. The cleanup command removes that entire folder.

Next, try the [simulator](README.md) or [work on copies of your photos](companion.md). The simulator starts with a line beginning `T7 lab`. Enter `quit` inside the simulator to return to Bash.

## 8. Come back another day

**PowerShell · any folder · regular window**

```powershell
wsl.exe -d Ubuntu-24.04
```

**Bash · Ubuntu · start in any folder**

```bash
cd ~/rebel-t7-stills
source .venv/bin/activate
python3 -m companion --help
```

Your installation stays on disk. You only need to reactivate the environment in each new shell. When finished, use `deactivate` in Bash, then `exit` to leave Ubuntu.

## If a command fails

| Message or symptom | What to do |
|---|---|
| PowerShell says `make`, `sudo` or `source` is unrecognized | Use step 3. Wait for the Linux prompt before trying the command again |
| A command starting with `wsl.exe` fails or only shows help | In PowerShell run `wsl.exe --list --online` and check the spelling of Ubuntu 24.04. Consult the Microsoft guide above if WSL itself is unavailable |
| The path begins with `/mnt/c/` | In Bash, `cd ~` takes you back to your Linux home. Use step 5 or step 8 as appropriate |
| `Makefile` missing or `No module named companion` | Check `pwd` and `ls` in Bash. The correct folder contains `Makefile`, `companion` and `docs` |
| `.venv/bin/activate` missing | Check the folder first, then complete step 6 in Ubuntu |
| The lab reports an invalid operation for a Python command | Type `quit` and wait for the Bash prompt. Run the Python command there |
| `File exists` | Keep your results. Reuse existing samples, skip the generator and choose a new output filename or folder |
| File Explorer did not open | In Windows File Explorer enter `\\wsl$` in the address bar. Choose your Ubuntu distribution, then **home → your Linux username** |
