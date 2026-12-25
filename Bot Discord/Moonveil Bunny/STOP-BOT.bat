@echo off
rem Moonveil Bunny: stops the bot cleanly (also one that started by itself at boot).
setlocal
cd /d "%~dp0"
set "NODE_EXE=node"
if exist "%~dp0runtime\node.exe" set "NODE_EXE=%~dp0runtime\node.exe"
if not "%NODE_EXE%"=="node" goto havenode
where node >nul 2>nul
if errorlevel 1 goto nonode
:havenode
"%NODE_EXE%" "%~dp0tools\run.js" --stop
echo.
pause
exit /b 0

:nonode
echo Node.js was not found on this machine.
echo Use the full server zip (it has the runtime folder), or install Node.js 20 or newer from https://nodejs.org
echo.
pause
exit /b 1
