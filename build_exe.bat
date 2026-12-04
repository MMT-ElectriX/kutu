@echo off
setlocal
rem Builds Kutu.exe (no Python needed to run it) into dist\Kutu\, then the installer and SHA256SUMS.
rem The real work is in scripts\build.py, the same file GitHub uses for releases.
cd /d "%~dp0"
set "VENV=%LOCALAPPDATA%\Kutu\venv"
if not exist "%VENV%\.kutu_ready" (
  echo Run Kutu.bat once first so the environment gets set up.
  pause
  exit /b 1
)
rem The old build has to go first; Windows won't let it while Kutu.exe from it is running
if exist "%~dp0dist\Kutu" (
  rmdir /s /q "%~dp0dist\Kutu" 2>nul
  if exist "%~dp0dist\Kutu" (
    echo The old build in dist\Kutu is in use, so it can't be replaced.
    echo Quit Kutu completely ^(tray icon, right-click, Quit Kutu^), close any window showing that folder, then try again.
    pause
    exit /b 1
  )
)
echo Building Kutu. This takes a few minutes...
"%VENV%\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements-build.txt > build_log.txt 2>&1
if errorlevel 1 (
  echo Couldn't install the build tools. See build_log.txt
  echo If Kutu is running from Kutu.bat, quit it first: its files can't be updated while it runs.
  pause
  exit /b 1
)
"%VENV%\Scripts\python.exe" "%~dp0scripts\build.py" >> build_log.txt 2>&1
if errorlevel 1 (
  echo Build failed. See build_log.txt
  pause
  exit /b 1
)
echo Built: dist\Kutu\Kutu.exe
if exist "%~dp0dist\Kutu-Setup-*.exe" (
  for %%F in ("%~dp0dist\Kutu-Setup-*.exe") do echo Built: dist\%%~nxF and dist\SHA256SUMS
) else (
  echo.
  echo Inno Setup isn't installed, so no installer was made. To get it: winget install JRSoftware.InnoSetup
)
pause
