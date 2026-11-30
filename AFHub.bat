@echo off
setlocal
cd /d "%~dp0app"
if "%~1"=="" (
  set "PYTHONPATH=%~dp0app;%~dp0afhub"
  "%~dp0.venv\Scripts\python.exe" "%~dp0afhub\run.py"
) else (
  "%~dp0.venv\Scripts\python.exe" -m af_hub %*
)
