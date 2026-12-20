@echo off
setlocal
cd /d "%~dp0"
set "source="
if not exist ".wheels\" set "source=--online"
if not exist "data\regions\US\CO\laws\crs2026-htm.zip" set "source=--online"
py -3.12 reproduce.py %source% --state --quick --app
if errorlevel 1 pause
