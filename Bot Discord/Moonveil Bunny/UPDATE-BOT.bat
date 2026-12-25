@echo off
rem Moonveil Bunny: updates the bot to a newer version. Keeps .env, data and logs.
rem Put the new MoonVeil-Bunny-(version)-server.zip in this folder, then double-click this file.
rem Everything is in one block: cmd reads the whole block before the update replaces this file.
(
  setlocal EnableDelayedExpansion
  cd /d "%~dp0"
  title Moonveil Bunny update
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\update.ps1" -Root "%~dp0."
  set "CODE=!ERRORLEVEL!"
  echo.
  pause
  exit /b !CODE!
)
