@echo off
title WAY 2 FUTURE - Career Guidance Portal
cd /d "%~dp0"
echo.
echo  Starting WAY 2 FUTURE server...
echo  Open http://localhost:8000 in your browser.
echo  Press Ctrl+C to stop.
echo.
python server.py
if errorlevel 1 (
  echo.
  echo  Python was not found or the server failed to start.
  echo  Install Python 3.9+ and make sure it is on your PATH.
  pause
)
