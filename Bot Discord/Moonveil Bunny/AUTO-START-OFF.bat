@echo off
rem Moonveil Bunny: stops the bot from starting by itself at boot.
rem Needs administrator rights: Windows asks for them.
setlocal
cd /d "%~dp0"
net session >nul 2>&1
if not errorlevel 1 goto admin
echo Asking Windows for administrator rights...
set "MB_SELF=%~f0"
powershell -NoProfile -Command "Start-Process -FilePath $env:ComSpec -ArgumentList ('/c \"\"' + $env:MB_SELF + '\"\"') -Verb RunAs"
if errorlevel 1 pause
exit /b 0
:admin
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\boot-task.ps1" -Root "%~dp0." -Remove
echo.
pause
