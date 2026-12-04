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
"%VENV%\Scripts\python.exe" -m pip install --disable-pip-version-check pyinstaller > build_log.txt 2>&1
"%VENV%\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed --name Kutu ^
  --icon "%~dp0assets\kutu.ico" --add-data "%~dp0assets;assets" ^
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
