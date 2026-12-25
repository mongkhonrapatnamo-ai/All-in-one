@echo off
rem Addon Generator v2 launcher - keep this file ASCII only (Thai text breaks cmd parsing)
rem Built by agent\release.py from agent\release_kit\start.bat
chcp 65001 >nul
title Addon Generator v2
cd /d "%~dp0"
rem Models that sit next to this file (AI\) win over the default Ollama folder
if exist "%~dp0AI\manifests\" set "OLLAMA_MODELS=%~dp0AI"

rem Pick a real Python 3.10+ (the Microsoft Store "python" stub fails this check)
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if not errorlevel 1 goto run_py
python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul
if not errorlevel 1 goto run_python
set "PYEXE="
for /d %%d in ("%LOCALAPPDATA%\Programs\Python\Python3*" "%ProgramFiles%\Python3*") do if exist "%%~d\python.exe" set "PYEXE=%%~d\python.exe"
if defined PYEXE goto run_found
echo.
echo   Python was not found. Double-click install.bat first.
goto end

:run_py
py -3 agent\launcher.py %*
goto end

:run_python
python agent\launcher.py %*
goto end

:run_found
"%PYEXE%" agent\launcher.py %*
goto end

:end
echo.
pause
