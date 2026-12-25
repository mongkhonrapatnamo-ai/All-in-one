@echo off
rem Lets other devices reach this computer: the Minecraft server (server\bedrock_server.exe) and the voice web page
rem (TCP ports 8790-8791, private networks only: home Wi-Fi and Tailscale). Windows asks for permission (UAC): click Yes.
rem To undo: Windows Security > Firewall > Advanced settings > Inbound Rules > delete the two "Bedrock-Web" rules.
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
netsh advfirewall firewall delete rule name="Bedrock-Web Minecraft Server" >nul 2>&1
netsh advfirewall firewall add rule name="Bedrock-Web Minecraft Server" dir=in action=allow program="%~dp0server\bedrock_server.exe" enable=yes profile=any
netsh advfirewall firewall delete rule name="Bedrock-Web Voice Page" >nul 2>&1
netsh advfirewall firewall add rule name="Bedrock-Web Voice Page" dir=in action=allow protocol=TCP localport=8790-8791 enable=yes profile=private
if errorlevel 1 (
  echo Could not add the firewall rules.
) else (
  echo Done. Other devices can now reach the Minecraft server and the voice page.
)
pause
