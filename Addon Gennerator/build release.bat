@echo off
rem Build the portable editions: release\Addon Generator v1\ and release\Addon Generator v2\
rem Keep this file ASCII only (Thai text breaks cmd parsing). Options are passed to agent\release.py:
rem   v1 / v2            build only that edition
rem   --with-projects    also copy workspace projects whose name does not start with _
rem   --zip              also write a .zip next to each folder
rem   --force            rebuild even if the old copy has new projects / library changes
rem   --out=D:\folder    write somewhere else instead of release\
chcp 65001 >nul
title Addon Generator - build release
cd /d "%~dp0"
python agent\release.py %*
echo.
pause
