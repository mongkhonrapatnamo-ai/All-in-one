# Moonveil Bunny: updates this bot folder from a newer MoonVeil-Bunny-<version>-server.zip. Keeps .env, data and logs.
# UPDATE-BOT.bat runs this. Put the new zip in the bot folder (or in Downloads) first.
# It unzips to a temporary folder and runs the NEW version's updater (tools\update.js) with the NEW node.exe,
# so the files of this folder (node.exe too) are free to be replaced.
# (no Thai text in this script: Windows PowerShell 5.1 reads it as ANSI)
param([string]$Root = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$code = 1
$tmp = $null
try {
  $Root = (Resolve-Path -LiteralPath $Root).Path
  $places = @($Root, (Join-Path $env:USERPROFILE 'Downloads')) | Where-Object { Test-Path -LiteralPath $_ }
  $zip = $places | ForEach-Object { Get-ChildItem -LiteralPath $_ -Filter 'MoonVeil-Bunny-*-server.zip' -File } |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $zip) {
    Write-Host 'No new version found. Put the new MoonVeil-Bunny-<version>-server.zip in this folder, then run UPDATE-BOT.bat again:'
    Write-Host "  $Root"
    exit 1
  }
  Write-Host "New version: $($zip.FullName)"
  Write-Host 'Unpacking...'
  $tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('moonveil-update-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
  [System.IO.Compression.ZipFile]::ExtractToDirectory($zip.FullName, $tmp)
  $new = Get-ChildItem -LiteralPath $tmp -Directory |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'tools\update.js') } | Select-Object -First 1
  if (-not $new) { throw 'This zip is not a Moonveil Bunny server zip (version 2.7.5 or newer).' }
  $node = Join-Path $new.FullName 'runtime\node.exe'
  if (-not (Test-Path -LiteralPath $node)) { $node = (Get-Command node.exe).Source }
  & $node (Join-Path $new.FullName 'tools\update.js') --from $new.FullName --to $Root
  $code = $LASTEXITCODE
  if ($code -eq 0) {
    Remove-Item -LiteralPath $zip.FullName -Force -ErrorAction SilentlyContinue
  } elseif ($code -eq 3) {
    Write-Host "The zip was left where it is: $($zip.FullName)"
  }
} catch {
  Write-Host ('Update failed: ' + $_.Exception.Message)
  $code = 1
} finally {
  if ($tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue }
}
exit $code
