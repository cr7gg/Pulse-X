@echo off
setlocal
pushd "%~dp0" || exit /b 1
for %%F in ("tools\windows.py" "tools\setup_windows.py" "tools\prepare.py" "tools\verify.py" "runtime\pulse_x.rs" "runtime\launcher.rs" "runtime\Play-Pulse-X.cmd" "tests\policy.rs" "tests\comparison.rs.in" "PULSE-X.md") do (
 if not exist "%%~F" (
  echo Missing build file: %%~F
  echo.
  echo The build needs the entire Pulse-X folder.
  echo 1. Close this window and find the downloaded ZIP in File Explorer.
  echo 2. Right-click the ZIP and choose Extract All.
  echo 3. Open the extracted Pulse-X folder and double-click Build-Windows.cmd.
  echo Keep the tools, runtime and tests folders beside this file.
  popd
  pause
  exit /b 2
 )
)
where python >nul 2>&1
if errorlevel 1 (
 echo Install Python 3.10 or later and add it to PATH.
 popd
 pause
 exit /b 1
)
python "%~dp0tools\windows.py"
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" echo See README.md for build prerequisites.
popd
pause
exit /b %RESULT%
