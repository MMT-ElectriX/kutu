@echo off
setlocal
rem Builds a standalone Kutu.exe (no Python needed to run it) into dist\Kutu\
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
"%VENV%\Scripts\python.exe" -m pip install --disable-pip-version-check pyinstaller > build_log.txt 2>&1
"%VENV%\Scripts\python.exe" "%~dp0scripts\version_info.py" "%LOCALAPPDATA%\Kutu\build\version.txt" >> build_log.txt 2>&1
"%VENV%\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --name Kutu ^
  --icon "%~dp0assets\kutu.ico" --add-data "%~dp0assets;assets" ^
  --version-file "%LOCALAPPDATA%\Kutu\build\version.txt" ^
  --workpath "%LOCALAPPDATA%\Kutu\build" --specpath "%LOCALAPPDATA%\Kutu\build" ^
  "%~dp0kutu.pyw" >> build_log.txt 2>&1
if errorlevel 1 (
  echo Build failed. See build_log.txt
  pause
  exit /b 1
)
"%VENV%\Scripts\python.exe" "%~dp0scripts\notices.py" "%~dp0dist\Kutu\THIRD-PARTY-NOTICES.txt" >> build_log.txt 2>&1
if errorlevel 1 (
  echo Couldn't write the license notices. See build_log.txt
  pause
  exit /b 1
)
echo Built: dist\Kutu\Kutu.exe

rem --- the installer (needs Inno Setup 6: winget install JRSoftware.InnoSetup)
set "ISCC="
for %%P in ("%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" "%ProgramFiles%\Inno Setup 6\ISCC.exe") do (
  if exist %%P set "ISCC=%%~P"
)
if not defined ISCC (
  echo.
  echo Inno Setup isn't installed, so no installer was made. To get it: winget install JRSoftware.InnoSetup
  pause
  exit /b 0
)
for /f "delims=" %%V in ('call "%VENV%\Scripts\python.exe" "%~dp0scripts\version_info.py" --print') do set "KUTU_VERSION=%%V"
del /q "%~dp0dist\Kutu-Setup-*.exe" 2>nul
"%ISCC%" /Q /DAppVersion=%KUTU_VERSION% "%~dp0installer\kutu.iss" >> build_log.txt 2>&1
if errorlevel 1 (
  echo Installer build failed. See build_log.txt
  pause
  exit /b 1
)
"%VENV%\Scripts\python.exe" "%~dp0scripts\checksums.py" "%~dp0dist" >> build_log.txt 2>&1
echo Built: dist\Kutu-Setup-%KUTU_VERSION%.exe and dist\SHA256SUMS
pause
