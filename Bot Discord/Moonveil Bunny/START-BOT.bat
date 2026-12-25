@echo off
rem Moonveil Bunny: double-click to start the bot. Keep this window open; closing it stops the bot.
rem First start: asks for the bot token and shows the staff password once.
setlocal
cd /d "%~dp0"
title Moonveil Bunny
set "NODE_EXE=node"
if exist "%~dp0runtime\node.exe" set "NODE_EXE=%~dp0runtime\node.exe"
if not "%NODE_EXE%"=="node" goto havenode
where node >nul 2>nul
if errorlevel 1 goto nonode
:havenode
"%NODE_EXE%" "%~dp0tools\run.js" %*
set "CODE=%ERRORLEVEL%"
rem a clean stop (STOP-BOT.bat, an update) closes this window; a problem keeps it open to read
if not "%CODE%"=="0" pause
exit /b %CODE%

:nonode
echo Node.js was not found on this machine.
echo Use the full server zip (it has the runtime folder), or install Node.js 20 or newer from https://nodejs.org
echo.
pause
exit /b 1
