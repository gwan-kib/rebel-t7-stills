@echo off
setlocal
pushd "%~dp0" || exit /b 1
".venv\Scripts\python.exe" "windows_menu.py"
if errorlevel 1 pause
popd
