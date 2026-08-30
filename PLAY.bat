@echo off
title RETRO INVADERS
cd /d "%~dp0"
rem launch without a console window when pythonw is available
where pythonw >nul 2>&1
if %errorlevel%==0 (
  start "" pythonw space_invaders.py %*
) else (
  python space_invaders.py %*
)
