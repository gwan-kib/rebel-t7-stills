@echo off
setlocal
pushd "%~dp0" || exit /b 1
call "rebel-t7-stills\T7.cmd"
popd
