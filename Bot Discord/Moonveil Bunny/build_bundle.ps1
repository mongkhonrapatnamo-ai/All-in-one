# Builds dist\MoonVeil-Bunny-<version>-server.zip: everything needed to run the bot on your own machine with one click.
# Run:  powershell -ExecutionPolicy Bypass -File build_bundle.ps1
#
# The zip has NO .env, NO data folder and NO logs: no bot token, no data key, no shop or customer data.
# To move a running shop, copy .env and the data folder to the new machine by hand (the Thai guide in the zip says how).
# It includes node.exe from this machine (runtime folder), so a Windows x64 machine needs nothing installed.
# (no Thai text in this script: Windows PowerShell 5.1 reads it as ANSI)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
$root = $PSScriptRoot
$version = (Get-Content -LiteralPath (Join-Path $root 'package.json') -Raw | ConvertFrom-Json).version
$name = 'MoonVeil-Bunny'   # the folder inside the zip; the version is in the zip name
$distDir = Join-Path $root 'dist'
New-Item -ItemType Directory -Force -Path $distDir | Out-Null
$out = Join-Path $distDir "MoonVeil-Bunny-$version-server.zip"
if (Test-Path -LiteralPath $out) { Remove-Item -LiteralPath $out -Force }

$nodeExe = (Get-Command node.exe).Source
$nodeVersion = (& $nodeExe -v).Trim()
$nodeArch = (& $nodeExe -p 'process.arch').Trim()
if ($nodeArch -ne 'x64') { Write-Warning "node.exe on this machine is $nodeArch, so the zip runs only on $nodeArch Windows" }

# Only these are taken. Everything else (.env, data, logs, tests, dist, Discloud files) stays out.
$rootFiles = @('package.json', 'package-lock.json', '.env.example',
  'START-BOT.bat', 'STOP-BOT.bat', 'UPDATE-BOT.bat', 'AUTO-START-ON.bat', 'AUTO-START-OFF.bat', 'start.sh', 'stop.sh',
  'ecosystem.config.js', 'pm2-boot-task.ps1')
$rootFiles += Get-ChildItem -LiteralPath $root -File | Where-Object { $_.Extension -in '.md', '.txt' } | ForEach-Object { $_.Name }
$dirs = @('src', 'locales', 'assets', 'tools', 'node_modules')

$files = New-Object System.Collections.Generic.List[string]
foreach ($f in $rootFiles) {
  if (-not (Test-Path -LiteralPath (Join-Path $root $f))) { throw "Missing file: $f" }
  $files.Add($f)
}
foreach ($d in $dirs) {
  Get-ChildItem -LiteralPath (Join-Path $root $d) -Recurse -File -Force | ForEach-Object { $files.Add($_.FullName.Substring($root.Length + 1)) }
}

# a file that may hold a secret or shop data never goes in (nor an old version kept by the updater)
function Test-Forbidden([string]$path) {
  $p = $path -replace '\\', '/'
  $leaf = ($p -split '/')[-1]
  return ($leaf -eq '.env') -or ($leaf -like '.env.*' -and $leaf -ne '.env.example') -or
         ($p -match '^(data|logs|previous-version)/') -or ($leaf -like '*.sealed') -or ($leaf -eq 'database.json')
}
$bad = @($files | Where-Object { Test-Forbidden $_ })
if ($bad.Count) { throw ('Refusing to build, these must not be shipped: ' + ($bad -join ', ')) }

$zip = [System.IO.Compression.ZipFile]::Open($out, 'Create')
try {
  foreach ($f in $files) {
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, (Join-Path $root $f), "$name/" + ($f -replace '\\', '/'), 'Optimal') | Out-Null
  }
  [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $nodeExe, "$name/runtime/node.exe", 'Optimal') | Out-Null
  $readme = "Node.js $nodeVersion for Windows ($nodeArch), the official build from https://nodejs.org (MIT license: https://github.com/nodejs/node/blob/main/LICENSE).`r`n" +
            "START-BOT.bat uses this node.exe, so nothing has to be installed. On Linux, install Node.js 20 or newer instead.`r`n"
  $writer = New-Object System.IO.StreamWriter(($zip.CreateEntry("$name/runtime/README.txt")).Open())
  try { $writer.Write($readme) } finally { $writer.Dispose() }
} finally { $zip.Dispose() }

# check what was written
$check = [System.IO.Compression.ZipFile]::OpenRead($out)
try {
  $names = @($check.Entries | ForEach-Object { $_.FullName })
  $leak = @($names | Where-Object { Test-Forbidden ($_.Substring($name.Length + 1)) })
  if ($leak.Count) { throw ('The zip holds files it must not: ' + ($leak -join ', ')) }
} finally { $check.Dispose() }
$mb = [math]::Round((Get-Item -LiteralPath $out).Length / 1MB, 1)
Write-Host "Built $out ($($names.Count) files, $mb MB, Node.js $nodeVersion). No .env, no data, no logs inside."
