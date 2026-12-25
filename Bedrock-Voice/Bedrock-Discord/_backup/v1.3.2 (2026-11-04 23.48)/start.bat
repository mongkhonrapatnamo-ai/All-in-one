@echo off
rem Starts the Minecraft server (server\) and the Discord bot together. Stop with Ctrl+C or by typing: stop
cd /d "%~dp0"
title Bedrock-Discord
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js was not found. Install Node.js 22 or newer from https://nodejs.org and run this again.
  pause
  exit /b 1
)
node bot\main.js
echo.
pause
