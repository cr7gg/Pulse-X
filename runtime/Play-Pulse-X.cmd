@echo off
setlocal DisableDelayedExpansion
if not exist "%~dp0vodka.exe" goto missing
if not exist "%~dp0vodka-launcher.exe" goto missing
echo Pulse X - experimental VODKA build
echo 1. Adaptive texture budget
echo 2. Original VODKA texture budget
choice /c 12 /n /m "Choose 1 or 2: "
if errorlevel 3 exit /b 1
if not errorlevel 1 exit /b 1
if errorlevel 2 (set "PULSE_X_PROFILE=off") else (set "PULSE_X_PROFILE=auto")
set "LARP_HITCH_MS=65"
pushd "%~dp0" || exit /b 2
if "%~1"=="" goto gui
if not exist "%~f1" goto invalid
"%~dp0vodka.exe" run "%~f1" --execute --console series-s
goto finish
:gui
echo Exit any previous launcher completely before switching profiles.
"%~dp0vodka-launcher.exe"
:finish
set "RESULT=%ERRORLEVEL%"
popd
if not "%RESULT%"=="0" pause
exit /b %RESULT%
:invalid
popd
echo The selected title executable does not exist.
pause
exit /b 2
:missing
echo This command needs the compiled Pulse X package. Extract it completely first.
pause
exit /b 2
