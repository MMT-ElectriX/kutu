@echo off
setlocal EnableExtensions
cd /d "%~dp0"
rem Python environment lives outside OneDrive so it isn't synced or locked mid-install
set "VENV=%LOCALAPPDATA%\Kutu\venv"
set "LOG=%~dp0setup_log.txt"
if exist "%VENV%\.kutu_ready" goto run

echo First run: setting up Kutu. This happens once and takes about a minute...
> "%LOG%" echo Kutu setup log  %DATE% %TIME%
>>"%LOG%" echo Folder: %~dp0
>>"%LOG%" echo Venv:   %VENV%

rem ---- find a real Python (the Microsoft Store shortcut fails this test)
set "PY="
py -3 -c "import sys" >nul 2>&1 && set "PY=py -3"
if not defined PY python -c "import sys" >nul 2>&1 && set "PY=python"
if not defined PY goto nopython
>>"%LOG%" echo Using: %PY%
%PY% -c "import sys,platform;print(sys.version);print(sys.executable);print(platform.platform())" >>"%LOG%" 2>&1
>>"%LOG%" echo --- where python / py
where python >>"%LOG%" 2>&1
where py >>"%LOG%" 2>&1

if exist "%VENV%" rmdir /s /q "%VENV%"
if not exist "%LOCALAPPDATA%\Kutu" mkdir "%LOCALAPPDATA%\Kutu"

rem ---- attempt 1: normal venv
>>"%LOG%" echo --- attempt 1: venv with pip
%PY% -m venv "%VENV%" >>"%LOG%" 2>&1
if not errorlevel 1 goto install

rem ---- attempt 2: venv without pip, then bootstrap pip ourselves
>>"%LOG%" echo --- ensurepip error details
"%VENV%\Scripts\python.exe" -m ensurepip --upgrade --default-pip >>"%LOG%" 2>&1
if exist "%VENV%" rmdir /s /q "%VENV%"
>>"%LOG%" echo --- attempt 2: venv without pip + get-pip.py
%PY% -m venv --without-pip "%VENV%" >>"%LOG%" 2>&1
if errorlevel 1 goto fail
curl.exe -sSL https://bootstrap.pypa.io/get-pip.py -o "%TEMP%\kutu-get-pip.py" >>"%LOG%" 2>&1
if errorlevel 1 goto fail
"%VENV%\Scripts\python.exe" "%TEMP%\kutu-get-pip.py" --no-warn-script-location >>"%LOG%" 2>&1
if errorlevel 1 goto fail

:install
>>"%LOG%" echo --- installing packages
"%VENV%\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt >>"%LOG%" 2>&1
if errorlevel 1 goto fail
"%VENV%\Scripts\python.exe" -c "import PySide6.QtWidgets, PIL; print('imports ok')" >>"%LOG%" 2>&1
if errorlevel 1 goto fail
echo ok> "%VENV%\.kutu_ready"
>>"%LOG%" echo SETUP OK

:run
start "" "%VENV%\Scripts\pythonw.exe" "%~dp0kutu.pyw"
exit /b 0

:nopython
>>"%LOG%" echo No working Python found.
echo.
echo Python was not found. Install it with:  winget install Python.Python.3.12
echo then double-click Kutu.bat again.
pause
exit /b 1

:fail
>>"%LOG%" echo SETUP FAILED
echo.
echo Setup failed. Everything it tried is in setup_log.txt (next to Kutu.bat).
pause
exit /b 1
