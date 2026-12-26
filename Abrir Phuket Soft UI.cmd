@echo off
cd /d "%~dp0"
start "" pythonw.exe -I -B "preview.py" --open
