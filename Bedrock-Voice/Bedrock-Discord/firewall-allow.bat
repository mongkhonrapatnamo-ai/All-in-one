@echo off
rem Lets other devices reach the Minecraft server: phones on the home Wi-Fi and friends through Tailscale.
rem It adds one Windows Firewall rule, only for server\bedrock_server.exe. Windows asks for permission (UAC): click Yes.
rem To undo: Windows Security > Firewall > Advanced settings > Inbound Rules > "Bedrock-Discord Minecraft Server" > Delete
cd /d "%~dp0"
net session >nul 2>&1
if errorlevel 1 (
  echo Asking Windows for permission...
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
if not exist "%~dp0server\bedrock_server.exe" (
  echo server\bedrock_server.exe was not found next to this file.
  pause
  exit /b 1
)
netsh advfirewall firewall delete rule name="Bedrock-Discord Minecraft Server" >nul 2>&1
netsh advfirewall firewall add rule name="Bedrock-Discord Minecraft Server" dir=in action=allow program="%~dp0server\bedrock_server.exe" enable=yes profile=any
if errorlevel 1 (
  echo Could not add the firewall rule.
) else (
  echo Done. Other devices can now connect to the Minecraft server.
  echo On the control page, press the "check firewall again" button.
)
pause
