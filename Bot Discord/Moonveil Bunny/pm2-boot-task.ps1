# Run ONCE on the server machine, in PowerShell opened "as Administrator", AFTER:
#   npm install -g pm2
#   pm2 start ecosystem.config.js
#   pm2 save
# It creates a Windows Task Scheduler task that runs "pm2 resurrect" at every boot,
# so the bot comes back after a restart or a Windows Update, even before anyone logs in.
# To remove it later:  Unregister-ScheduledTask -TaskName "Moonveil Bunny (pm2)" -Confirm:$false

$ErrorActionPreference = 'Stop'
$taskName = 'Moonveil Bunny (pm2)'

$pm2 = (Get-Command pm2.cmd -ErrorAction SilentlyContinue).Source
if (-not $pm2) { throw 'pm2 not found. Run "npm install -g pm2" first (as the same Windows user).' }

$dump = Join-Path $env:USERPROFILE '.pm2\dump.pm2'
if (-not (Test-Path $dump)) { throw 'No saved pm2 list. Run "pm2 start ecosystem.config.js" and then "pm2 save" first.' }

# Runs as this Windows user (pm2 keeps its list in this user's folder). S4U = no password stored, works without logging in.
$action    = New-ScheduledTaskAction -Execute $pm2 -Argument 'resurrect'
$trigger   = New-ScheduledTaskTrigger -AtStartup
$trigger.Delay = 'PT45S'   # give the network 45 seconds after boot
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType S4U -RunLevel Limited
$settings  = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
               -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Minutes 5)

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force | Out-Null
Write-Host "Task '$taskName' created. It runs: $pm2 resurrect  (at boot, as $env:USERNAME)"
Write-Host 'Test it now: restart Windows, wait 1-2 minutes, then run "pm2 status" - moonveil-bunny should be online.'
