@echo off
setlocal
set "T7_HOME=%~dp0"
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $folder=[Environment]::GetFolderPath('DesktopDirectory'); $dest=Join-Path $folder 'T7 USB Diagnostics.lnk'; if (Test-Path -LiteralPath $dest){throw 'Shortcut already exists'}; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($dest); $s.TargetPath=Join-Path $env:T7_HOME 'T7-Diagnostics.exe'; $s.WorkingDirectory=$env:T7_HOME; $s.Description='Read-only Rebel T7 photography diagnostics'; $s.Save(); if (!(Test-Path -LiteralPath $dest)){throw 'Shortcut not created'}"
if errorlevel 1 exit /b 1
