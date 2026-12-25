# Moonveil Bunny: makes the bot start by itself when Windows starts, before anyone logs in.
# AUTO-START-ON.bat runs this as administrator; AUTO-START-OFF.bat runs it with -Remove.
# The bot then runs in the background with no window: logs\bot.log has what it prints, STOP-BOT.bat stops it.
# (no Thai text in this script: Windows PowerShell 5.1 reads it as ANSI)
param(
  [string]$Root = (Split-Path -Parent $PSScriptRoot),
  [switch]$Remove
)
$ErrorActionPreference = 'Stop'
$taskName = 'Moonveil Bunny'

try {
  if ($Remove) {
    if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
      Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
      Write-Host 'Done: the bot no longer starts by itself when Windows starts.'
    } else {
      Write-Host 'The bot was not set to start by itself. Nothing to remove.'
    }
    Write-Host 'A bot that runs now keeps running. To stop it: STOP-BOT.bat'
    exit 0
  }

  $Root = (Resolve-Path -LiteralPath $Root).Path
  $node = Join-Path $Root 'runtime\node.exe'
  if (-not (Test-Path -LiteralPath $node)) {
    $cmd = Get-Command node.exe -ErrorAction SilentlyContinue
    if (-not $cmd) { throw 'Node.js was not found. Use the full server zip (runtime folder) or install Node.js 20 or newer.' }
    $node = $cmd.Source
  }
  $run = Join-Path $Root 'tools\run.js'

  # The first start needs a keyboard (bot token, staff password shown once), so refuse until it was done.
  & $node $run --check
  if ($LASTEXITCODE -ne 0) {
    Write-Host ''
    Write-Host 'Not set up yet: start the bot once with START-BOT.bat (it asks for the token and shows the staff password),'
    Write-Host 'close that window, then run AUTO-START-ON.bat again.'
    exit 1
  }

  # Runs as this Windows user. S4U = no password stored, runs without logging in.
  $user      = "$env:USERDOMAIN\$env:USERNAME"
  $action    = New-ScheduledTaskAction -Execute $node -Argument ('"' + $run + '"') -WorkingDirectory $Root
  $trigger   = New-ScheduledTaskTrigger -AtStartup
  $trigger.Delay = 'PT1M'   # give the network a minute after boot
  $principal = New-ScheduledTaskPrincipal -UserId $user -LogonType S4U -RunLevel Limited
  $settings  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
                 -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew `
                 -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
  Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null

  Write-Host ''
  Write-Host "Done: the bot starts by itself about 1 minute after Windows starts (as $user, no login needed)."
  Write-Host 'It runs in the background with no window. What it prints: logs\bot.log'
  Write-Host 'Stop it: STOP-BOT.bat    Undo auto-start: AUTO-START-OFF.bat'
  Start-ScheduledTask -TaskName $taskName
  Write-Host 'Started it in the background now as well. (If the bot already runs in a window, that one keeps running instead.)'
} catch {
  Write-Host ('Failed: ' + $_.Exception.Message)
  exit 1
}
