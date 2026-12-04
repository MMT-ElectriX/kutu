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
echo Done: dist\Kutu\Kutu.exe
echo Tip: put yt-dlp.exe, ffmpeg.exe, ffprobe.exe (and deno.exe) in dist\Kutu\bin\ to make it fully portable.
pause
