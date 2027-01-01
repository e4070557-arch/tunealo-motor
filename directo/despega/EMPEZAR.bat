@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Despega en directo
set PY=
py -3 --version >nul 2>&1 && set PY=py -3
if not defined PY python --version >nul 2>&1 && set PY=python
if not defined PY (
  echo Falta Python, que es gratis. Lo instalo ahora...
  winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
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
entorno\Scripts\python conector.py
pause
