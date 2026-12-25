@echo off
rem ==== AddonWeb public site: share a link so other people can sign up and use it ====
rem Opens http://127.0.0.1:8790 + a Cloudflare quick tunnel (https://xxxx.trycloudflare.com)
rem The link is printed below. It changes every time you start this file. Keep this PC on.
chcp 65001 >nul
title AddonWeb PUBLIC (close this window = stop the shared link)
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo   Python not found. Install from https://www.python.org/downloads/
    echo   and tick "Add python.exe to PATH".
    echo.
    pause
    exit /b 1
)
if not exist "%~dp0tools\cloudflared.exe" (
    echo.
    echo   tools\cloudflared.exe not found - download it from
    echo   https://github.com/cloudflare/cloudflared/releases  ^(cloudflared-windows-amd64.exe^)
    echo   and save it as tools\cloudflared.exe
    echo.
    pause
    exit /b 1
)
python "%~dp0app\public_server.py" --tunnel
if errorlevel 1 (
    echo.
    echo   Public site stopped with an error - read the message above
    pause
)
