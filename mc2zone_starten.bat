@echo off
setlocal
pushd "%~dp0"

rem --- Python suchen (PATH, py-Launcher, Standard-Installationsorte) ---
set "PY="
for %%V in (313 312 311 310 39) do (
    if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set PY="%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
    if not defined PY if exist "%ProgramFiles%\Python%%V\python.exe" set PY="%ProgramFiles%\Python%%V\python.exe"
)
if not defined PY (
    where py >nul 2>nul && py -3 --version >nul 2>nul && set "PY=py -3"
)
if not defined PY (
    python --version >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo Python wurde nicht gefunden. / Python was not found.
    echo Bitte installieren / Please install: https://www.python.org/downloads/
    echo Bei der Installation "Add python.exe to PATH" anhaken / Check "Add python.exe to PATH".
    pause
    exit /b 1
)

%PY% mc2zone.py %*
if errorlevel 1 pause


