# -*- coding: utf-8 -*-
"""
build_portable.py
=================
แปลง auto_addon_injector.py → ไฟล์ .bat เดียวที่พกพาได้

ไฟล์ .bat ที่ได้ (AutoAddonInjector.bat) เอาไปวางเครื่องไหนก็ได้ กดครั้งเดียว:
  1. หา Python — ถ้าไม่มี ติดตั้งให้อัตโนมัติ (winget หรือโหลดจาก python.org)
  2. คลายตัวโปรแกรม .py ออกมาข้างๆ ไฟล์ .bat
  3. เปิดโปรแกรมแบบไม่มีหน้าต่าง cmd (โปรแกรมจะติดตั้ง pip package ที่เหลือเอง)

วิธีใช้:
    python build_portable.py
"""
import base64
import textwrap
from pathlib import Path

HERE       = Path(__file__).resolve().parent
SRC        = HERE / "auto_addon_injector.py"
OUT        = HERE / "AutoAddonInjector.bat"
PY_VERSION = "3.12.7"          # ใช้เฉพาะตอน winget ไม่มี → โหลดจาก python.org

# ── ส่วนสคริปต์ของ .bat (ด้านบนสุด ก่อน blob) ────────────────────────────────
# หมายเหตุ: marker ถูกต่อสตริงใน PowerShell (#B'+'64#) เพื่อไม่ให้ตรงกับตัวเอง
BAT_TEMPLATE = r"""@echo off
setlocal EnableExtensions EnableDelayedExpansion
title Auto Addon Injector - Setup
cd /d "%~dp0"

echo(
echo   ============================================================
echo      Auto Addon Injector  -  one-click setup ^& launcher
echo   ============================================================
echo(

rem ---------- 1) locate Python (pythonw preferred) ----------
call :find_python
if defined PYW    goto :extract
if defined PYEXE  goto :extract
if defined PYLNCH goto :extract

echo   [*] Python not found on this PC - installing now...
echo       (needs internet; this may take a few minutes)
echo(
call :install_python
call :find_python
if not defined PYW if not defined PYEXE if not defined PYLNCH (
    echo(
    echo   [X] Could not install Python automatically.
    echo       Install it manually from https://python.org
    echo       ^(tick "Add Python to PATH"^) then run this file again.
    echo(
    pause
    exit /b 1
)
echo   [OK] Python is ready.
echo(

:extract
set "APP=%~dp0auto_addon_injector.py"
echo   [*] Unpacking program files...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$t=[IO.File]::ReadAllText('%~f0');$m='#B'+'64#';$e='#END'+'B64#';$a=$t.IndexOf($m)+$m.Length;$b=$t.IndexOf($e);$d=$t.Substring($a,$b-$a) -replace '[^A-Za-z0-9+/=]','';[IO.File]::WriteAllBytes('%APP%',[Convert]::FromBase64String($d))"
if not exist "%APP%" (
    echo   [X] Failed to unpack program file.
    pause
    exit /b 1
)

echo   [*] Starting Auto Addon Injector...
echo       (first run installs a few Python packages - please wait)
if defined PYW (
    start "" "%PYW%" "%APP%"
) else if defined PYEXE (
    start "" "%PYEXE%" "%APP%"
) else (
    start "" py -w "%APP%"
)
exit /b 0

rem ============================================================
rem  subroutines
rem ============================================================
:find_python
set "PYW="
set "PYEXE="
set "PYLNCH="
for %%P in (pythonw.exe) do set "PYW=%%~$PATH:P"
for %%P in (python.exe)  do set "PYEXE=%%~$PATH:P"
if not defined PYW (
    for /f "delims=" %%F in ('where /r "%LOCALAPPDATA%\Programs\Python" pythonw.exe 2^>nul') do set "PYW=%%F"
)
if not defined PYEXE (
    for /f "delims=" %%F in ('where /r "%LOCALAPPDATA%\Programs\Python" python.exe 2^>nul') do set "PYEXE=%%F"
)
if not defined PYW if not defined PYEXE (
    where py >nul 2>&1 && set "PYLNCH=1"
)
goto :eof

:install_python
where winget >nul 2>&1
if not errorlevel 1 (
    echo   [*] Installing Python via winget...
    winget install -e --id Python.Python.3.12 --scope user --silent --accept-source-agreements --accept-package-agreements
    goto :eof
)
echo   [*] winget not available - downloading the official installer...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$u='https://www.python.org/ftp/python/__PYVER__/python-__PYVER__-amd64.exe';$o=Join-Path $env:TEMP 'aai_py_setup.exe';Write-Host '       downloading' $u;Invoke-WebRequest -Uri $u -OutFile $o;Write-Host '       running installer (silent)...';Start-Process $o -Wait -ArgumentList '/quiet InstallAllUsers=0 PrependPath=1 Include_pip=1 Include_tcltk=1'"
goto :eof

rem ============================================================
rem  The block below is base64 of auto_addon_injector.py.
rem  DO NOT edit anything past this line.
rem ============================================================
#B64#
__BLOB__
#ENDB64#
"""


def main():
    if not SRC.exists():
        raise SystemExit(f"ไม่พบไฟล์ต้นฉบับ: {SRC}")

    raw = SRC.read_bytes()
    b64 = base64.b64encode(raw).decode("ascii")
    blob = "\n".join(textwrap.wrap(b64, 120))

    bat = (BAT_TEMPLATE
           .replace("__PYVER__", PY_VERSION)
           .replace("__BLOB__", blob))

    # เขียนด้วย CRLF (batch ชอบ) และ BOM-less
    OUT.write_bytes(bat.replace("\n", "\r\n").encode("utf-8"))

    size_src = len(raw)
    size_out = OUT.stat().st_size
    print("=" * 56)
    print("  สร้างไฟล์พกพาสำเร็จ")
    print("=" * 56)
    print(f"  ต้นฉบับ : {SRC.name}  ({size_src:,} bytes)")
    print(f"  ผลลัพธ์ : {OUT.name}  ({size_out:,} bytes)")
    print()
    print("  เอาไฟล์นี้ไฟล์เดียวไปวางเครื่องอื่น แล้วดับเบิลคลิกได้เลย:")
    print(f"    {OUT}")
    print("=" * 56)


if __name__ == "__main__":
    main()
