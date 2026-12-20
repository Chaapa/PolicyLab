@echo off
cd /d "%~dp0"
py -3.12 reproduce.py --state --quick --app
if errorlevel 1 pause
