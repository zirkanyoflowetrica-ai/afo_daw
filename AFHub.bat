@echo off
setlocal
cd /d "%~dp0app"
if "%~1"=="" (
  "%~dp0.venv\Scripts\python.exe" -m af_hub.gui
) else (
  "%~dp0.venv\Scripts\python.exe" -m af_hub %*
)
