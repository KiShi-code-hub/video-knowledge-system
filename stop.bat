@echo off
setlocal enabledelayedexpansion
title Stop Video Knowledge Base
cls
echo.
echo === Stop Service on Port 9000 ===
echo.
set PID=
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":9000 " ^| findstr "LISTENING"') do (
    if not defined PID set PID=%%a
)
if defined PID (
    echo Found PID: %PID%
    taskkill /f /pid %PID% >nul 2>&1
    echo Service stopped.
) else (
    echo No running service found.
)
echo.
pause