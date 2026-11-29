@echo off
setlocal
cd /d "%~dp0app"
"%~dp0.venv\Scripts\python.exe" -m training_m %*
