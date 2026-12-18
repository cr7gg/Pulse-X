@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "tools\setup_windows.py" goto incomplete
if not exist "tools\windows.py" goto incomplete
if not exist "runtime\pulse_x.rs" goto incomplete
python "%~dp0tools\setup_windows.py"
set "RESULT=%ERRORLEVEL%"
popd
pause
exit /b %RESULT%
:incomplete
echo Extract the entire ZIP before running Setup-Windows.cmd.
popd
pause
exit /b 2
