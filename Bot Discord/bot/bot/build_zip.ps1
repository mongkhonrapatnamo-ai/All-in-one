# Builds MoonVeil-Bunny.zip for Discloud (files at the zip root, forward-slash paths)
# Run:  powershell -ExecutionPolicy Bypass -File build_zip.ps1
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$root = $PSScriptRoot
$out = Join-Path $root 'MoonVeil-Bunny.zip'
if (Test-Path $out) { Remove-Item $out -Force }

# (no Thai text in this script: Windows PowerShell 5.1 reads it as ANSI)
$files = @('package.json', 'discloud.config', '.env.example')
$files += Get-ChildItem $root -Filter '*.md' -File | ForEach-Object { $_.Name }
$files += Get-ChildItem (Join-Path $root 'src') -Recurse -File | ForEach-Object { $_.FullName.Substring($root.Length + 1) }
$files += Get-ChildItem (Join-Path $root 'assets') -File | ForEach-Object { $_.FullName.Substring($root.Length + 1) }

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
