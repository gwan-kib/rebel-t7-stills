@echo off
rem = r"""
setlocal
set "T7ROOT=%~dp0."
"%T7ROOT%\T7-Diagnostics\runtime\python.exe" -I -B -x "%~f0"
set "T7RESULT=%errorlevel%"
if not "%T7RESULT%"=="0" echo Update incomplete. Read the message above.
pause
exit /b %T7RESULT%
"""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import uuid
from zipfile import ZipFile

RELEASE = "ccad1dbd93e53e53a0bd963481970f19ae75c8bdddeda7e812a3dc7fe75f94a7"
OLD_EXE = "3d2022d0e5bd596dc258363a14ccd1fa5c35a0320d3a07e5065479b4ba5f12a0"
APP = "T7-Diagnostics"
EXE = APP + ".exe"

def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def verify(directory, manifest):
    for line in manifest.splitlines():
        expected, name = line.split("  ", 1)
        if digest(directory / name) != expected:
            raise RuntimeError("File verification failed for " + name)
    result = subprocess.run([directory / EXE, "--check"], cwd=directory, timeout=45)
    if result.returncode:
        raise RuntimeError("The offline launcher check failed.")

def update(parent, package):
    target = parent / APP
    if not target.is_dir() or target.resolve() != target:
        raise RuntimeError("Expected the original Dev folder at " + str(target))
    if digest(package) != RELEASE:
        raise RuntimeError("The 2.0 archive differs from the verified build.")
    print("Verifying the 2.0 package. Leave this window open.", flush=True)
    with ZipFile(package) as archive:
        manifest = archive.read(APP + "/SHA256SUMS.txt").decode("utf-8")
        if digest(target / EXE) != OLD_EXE:
            verify(target, manifest)
            print("The Dev copy is already verified as 2.0.")
            return
        if (target / "CanonSDK").exists() or (target / ".git").exists():
            raise RuntimeError("The Dev folder has changed. Preserve its local files before updating.")
        with tempfile.TemporaryDirectory(prefix="T7-stage-", dir=parent) as stage:
            archive.extractall(stage)
            incoming = Path(stage) / APP
            verify(incoming, manifest)
            backup = parent / ("T7-Diagnostics-backup-" + uuid.uuid4().hex[:8])
            print("Keeping the original installation at", backup, flush=True)
            target.rename(backup)
            try:
                incoming.rename(target)
                verify(target, manifest)
            except BaseException:
                if target.exists():
                    target.rename(incoming)
                backup.rename(target)
                print("Restored the original installation.")
                raise
    print("Installed and verified T7 Diagnostics 2.0 at", target / EXE)

if __name__ == "__main__":
    try:
        update(Path.home() / "Dev" / "Projects" / "Camara Repos",
               Path(os.environ["T7ROOT"]) / "T7-Diagnostics-2.0-Windows-x64.zip")
    except Exception as error:
        print("Could not finish:", error)
        print("Close T7 Diagnostics before trying again.")
        raise SystemExit(1)
