@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Despega en directo
set PY=
py -3 --version >nul 2>&1 && set PY=py -3
if not defined PY python --version >nul 2>&1 && set PY=python
rem Si no esta en el PATH, lo busca donde suele instalarse.
if not defined PY for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*" "%LOCALAPPDATA%\Python\pythoncore-3*" "%ProgramFiles%\Python3*" "C:\Python3*") do if exist "%%~D\python.exe" set PY="%%~D\python.exe"
if not defined PY for %%F in ("%LOCALAPPDATA%\Python\bin\python.exe" "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" "%SystemRoot%\py.exe" "%LOCALAPPDATA%\Microsoft\WindowsApps\py.exe" "%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe") do if not defined PY "%%~F" --version >nul 2>&1 && set PY="%%~F"
if not defined PY (
  echo Falta Python, que es gratis. Lo instalo ahora...
  set WG=winget
  where winget >nul 2>&1 || set WG="%LOCALAPPDATA%\Microsoft\WindowsApps\winget.exe"
  call %%WG%% install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
  echo.
  echo Cuando termine, cierra esta ventana y abre EMPEZAR otra vez.
  pause
  exit /b
)
if not exist entorno\Scripts\python.exe (
  echo Preparando todo. Solo tarda la primera vez...
  %PY% -m venv entorno
)
entorno\Scripts\python -c "import TikTokLive" >nul 2>&1 || entorno\Scripts\python -m pip install --disable-pip-version-check TikTokLive==7.0.1
entorno\Scripts\python conector.py %1
pause
