# Builds MoonVeil-Bunny.zip for Discloud (files at the zip root, forward-slash paths)
# Run:  powershell -ExecutionPolicy Bypass -File build_zip.ps1
#
# !!! WARNING !!!
# The zip contains your REAL .env (DISCORD_TOKEN and TRUEMONEY_PHONE) so Discloud can log in.
# Upload it ONLY to Discloud. Never send the zip in Discord, chat, email or a public drive.
# If the zip (or the token) was ever shared: Discord Developer Portal > your app > Bot > Reset Token,
# put the new token in .env, build the zip again and re-upload. The old token stops working at once.
#
# (no Thai text in this script: Windows PowerShell 5.1 reads it as ANSI)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$root = $PSScriptRoot
$out = Join-Path $root 'MoonVeil-Bunny.zip'
if (Test-Path $out) { Remove-Item $out -Force }

$files = @('package.json', 'discloud.config')
if (Test-Path (Join-Path $root '.env.example')) { $files += '.env.example' }
$files += Get-ChildItem $root -Filter '*.md' -File | ForEach-Object { $_.Name }
foreach ($dir in @('src', 'assets', 'locales')) {
  $files += Get-ChildItem (Join-Path $root $dir) -Recurse -File | ForEach-Object { $_.FullName.Substring($root.Length + 1) }
}

$zip = [System.IO.Compression.ZipFile]::Open($out, 'Create')
try {
  foreach ($f in $files) {
    $entry = $f -replace '\\', '/'
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, (Join-Path $root $f), $entry) | Out-Null
  }
  # .env: the real one when it exists, otherwise the template with placeholders
  $envSrc = if (Test-Path (Join-Path $root '.env')) { '.env' } else { '.env.example' }
  [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, (Join-Path $root $envSrc), '.env') | Out-Null
} finally { $zip.Dispose() }
Write-Host "Built $out ($envSrc -> .env)"
if ($envSrc -eq '.env') {
  Write-Warning 'This zip contains your real token. Upload it only to Discloud and never share it. If it leaks: Developer Portal > Bot > Reset Token.'
}
