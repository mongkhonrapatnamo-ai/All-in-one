# Addon Generator v2 — ติดตั้งในคลิกเดียว (install.bat เรียกไฟล์นี้)
# สร้างโดย agent\release.py จาก agent\release_kit\install.ps1 — ต้องเซฟแบบ UTF-8 มี BOM (PowerShell 5.1 อ่านภาษาไทยในไฟล์ไม่มี BOM เพี้ยน)
#   ลำดับ: Python 3.12 → ไลบรารี Python → Node.js LTS → Ollama → โมเดล AI ตาม agent\config.json → ทางลัดบนเดสก์ท็อป → เปิดโปรแกรม
#   มีอยู่แล้ว = ข้าม · ลง winget ก่อน ไม่ได้ค่อยโหลดตัวติดตั้งจากเว็บทางการ · รันซ้ำได้ (ทำต่อจากที่ค้าง)
param(
    [switch]$SkipModels,   # ไม่โหลดโมเดล AI (หลายสิบ GB) — โหลดทีหลังได้ด้วยการรัน install.bat ใหม่
    [switch]$NoShortcut,   # ไม่ทำทางลัดบนเดสก์ท็อป
    [switch]$NoLaunch      # ติดตั้งเสร็จแล้วไม่เปิดโปรแกรม
)

$ErrorActionPreference = 'Continue'
$ProgressPreference = 'SilentlyContinue'          # Invoke-WebRequest ใน PowerShell 5.1 ช้ามากถ้าวาดแถบความคืบหน้า
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}
$env:PYTHONIOENCODING = 'utf-8'                     # path ภาษาไทย (ชื่อผู้ใช้ไทย) อ่านจาก Python ได้ไม่เพี้ยน

$Root = $PSScriptRoot
$Name = 'Addon Generator v2'
$Edition = 'v2'
$Arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64' -or $env:PROCESSOR_ARCHITEW6432 -eq 'ARM64') { 'arm64' } else { 'x64' }
$Tmp = Join-Path $env:TEMP 'addon-generator-install'
$AiDir = Join-Path $Root 'AI'
$Summary = [ordered]@{}

function Say([string]$m, [string]$c = 'Gray') { Write-Host "  $m" -ForegroundColor $c }
function Ok([string]$m) { Say "✓ $m" 'Green' }
function Warn([string]$m) { Say "! $m" 'Yellow' }
function Bad([string]$m) { Say "✗ $m" 'Red' }
function Step([string]$m) { Write-Host ''; Write-Host "▶ $m" -ForegroundColor Cyan }

# PATH ใหม่จาก registry (ตัวติดตั้งเพิ่ม PATH ให้ แต่หน้าต่างที่เปิดอยู่ไม่รู้) + ของหน้าต่างนี้เดิม
function Update-Path {
    $all = @()
    foreach ($scope in 'Machine', 'User') {
        $v = [Environment]::GetEnvironmentVariable('Path', $scope)
        if ($v) { $all += $v -split ';' }
    }
    $all += $env:Path -split ';'
    $seen = @{}
    $keep = foreach ($d in $all) {
        $k = $d.Trim().TrimEnd('\').ToLower()
        if ($k -and -not $seen.ContainsKey($k)) { $seen[$k] = $true; $d.Trim() }
    }
    $env:Path = $keep -join ';'
}

function Add-PathDir([string]$Dir) {
    if (($env:Path -split ';' | ForEach-Object { $_.TrimEnd('\').ToLower() }) -notcontains $Dir.TrimEnd('\').ToLower()) {
        $env:Path = "$Dir;$env:Path"
    }
}

function Get-File([string]$Url, [string]$FileName) {
    New-Item -ItemType Directory -Force -Path $Tmp | Out-Null
    $dst = Join-Path $Tmp $FileName
    Say "… ดาวน์โหลด $Url"
    $curl = Get-Command curl.exe -ErrorAction SilentlyContinue
    if ($curl) {
        & $curl.Source -L --fail --retry 3 -o $dst $Url
        if ($LASTEXITCODE -eq 0 -and (Test-Path $dst)) { return $dst }
    }
    try {
        Invoke-WebRequest -Uri $Url -OutFile $dst -UseBasicParsing
        return $dst
    } catch {
        Bad "ดาวน์โหลดไม่ได้: $($_.Exception.Message)"
        return $null
    }
}

# รอเฉพาะตัวติดตั้ง (Start-Process -Wait รอโปรแกรมลูกด้วย — Ollama เปิดตัวเองค้างไว้หลังติดตั้ง = รอไม่จบ)
function Invoke-Installer([string]$File, [string[]]$Arguments, [switch]$Admin) {
    try {
        if ($Admin) { $p = Start-Process -FilePath $File -ArgumentList $Arguments -Verb RunAs -PassThru }
        else { $p = Start-Process -FilePath $File -ArgumentList $Arguments -PassThru }
        $p.WaitForExit()
        Update-Path
        return $true
    } catch {
        Bad "ติดตั้งไม่สำเร็จ: $($_.Exception.Message)"
        return $false
    }
}

function Install-Winget([string]$Id) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Say '· ไม่มี winget ในเครื่อง — ใช้ตัวติดตั้งจากเว็บแทน'
        return
    }
    Say "… winget install $Id"
    & winget install --id $Id --exact --silent --accept-package-agreements --accept-source-agreements
    Update-Path
}

# ---------------------------------------------------------------- Python
function Test-Python([string]$Exe, [string[]]$Pre = @()) {
    try {
        $out = & $Exe @Pre -c "import sys; print(sys.executable) if sys.version_info >= (3, 10) else sys.exit(1)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $out) { return ([string]($out | Select-Object -Last 1)).Trim() }
    } catch {}
    return $null
}

# ลำดับเดียวกับ start.bat: py -3 → python (ไม่เอาตัวหลอกของ Microsoft Store) → โฟลเดอร์ที่ตัวติดตั้งชอบลง
function Find-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $p = Test-Python 'py' @('-3')
        if ($p) { return $p }
    }
    foreach ($c in @(Get-Command python -All -ErrorAction SilentlyContinue)) {
        if ($c.Source -like '*\WindowsApps\*') { continue }
        $p = Test-Python $c.Source
        if ($p) { return $p }
    }
    $dirs = @(Get-ChildItem -Path "$env:LOCALAPPDATA\Programs\Python\Python3*", "$env:ProgramFiles\Python3*" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending)
    foreach ($d in $dirs) {
        $exe = Join-Path $d.FullName 'python.exe'
        if (Test-Path $exe) {
            $p = Test-Python $exe
            if ($p) { return $p }
        }
    }
    return $null
}

function Find-Exe([string]$Cmd, [string[]]$Paths) {
    $c = Get-Command $Cmd -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    foreach ($p in $Paths) {
        if (Test-Path $p) { Add-PathDir (Split-Path $p); return $p }
    }
    return $null
}
function Find-Node { Find-Exe 'node' @("$env:ProgramFiles\nodejs\node.exe", "$env:LOCALAPPDATA\Programs\nodejs\node.exe") }
function Find-Ollama { Find-Exe 'ollama' @("$env:LOCALAPPDATA\Programs\Ollama\ollama.exe", "$env:ProgramFiles\Ollama\ollama.exe") }

Write-Host ''
Write-Host "  $Name — ติดตั้งในคลิกเดียว" -ForegroundColor Magenta
Say "โฟลเดอร์: $Root"
Get-ChildItem -Path $Root -File -ErrorAction SilentlyContinue | Unblock-File -ErrorAction SilentlyContinue   # ไฟล์จาก zip ที่โหลดจากเน็ต: ไม่ต้องขึ้นเตือนทุกครั้งที่เปิด

Step 'Python 3'
$Py = Find-Python
if (-not $Py) {
    Install-Winget 'Python.Python.3.12'
    $Py = Find-Python
}
if (-not $Py) {
    $pyArch = if ($Arch -eq 'arm64') { 'arm64' } else { 'amd64' }
    $f = Get-File "https://www.python.org/ftp/python/3.12.10/python-3.12.10-$pyArch.exe" "python-3.12.10-$pyArch.exe"
    if ($f) {
        Say '… กำลังติดตั้ง Python 3.12.10'
        Invoke-Installer $f @('/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_launcher=1', 'InstallLauncherAllUsers=0', 'Include_test=0') | Out-Null
        $Py = Find-Python
    }
}
if ($Py) { Ok "Python: $Py" } else { Bad 'ติดตั้ง Python ไม่สำเร็จ — ลงเองจาก https://www.python.org/downloads/ (ติ๊ก Add python.exe to PATH) แล้วดับเบิลคลิก install.bat ใหม่' }
$Summary['Python'] = [bool]$Py

Step 'ไลบรารี Python (jsonschema, pillow)'
$Summary['ไลบรารี Python'] = $false
if ($Py) {
    & $Py -m pip --version *> $null
    if ($LASTEXITCODE -ne 0) { & $Py -m ensurepip --upgrade }
    & $Py -m pip install --disable-pip-version-check -r (Join-Path $Root 'requirements.txt')
    & $Py -c "import jsonschema, PIL" 2>$null
    if ($LASTEXITCODE -eq 0) { Ok 'jsonschema + pillow พร้อม'; $Summary['ไลบรารี Python'] = $true }
    else { Bad 'ลงไลบรารีไม่สำเร็จ (ต่อเน็ตอยู่ไหม?) — start.bat จะลองลงให้อีกครั้งตอนเปิด' }
}

Step 'Node.js LTS (เกมจำลองที่ทดลองรันสคริปต์ของแอดออน)'
$Node = Find-Node
if (-not $Node) {
    Install-Winget 'OpenJS.NodeJS.LTS'
    $Node = Find-Node
}
if (-not $Node) {
    $rel = $null
    try {
        $idx = Invoke-RestMethod -Uri 'https://nodejs.org/dist/index.json' -UseBasicParsing   # เก็บใส่ตัวแปรก่อน (PS 5.1 ส่ง array ทั้งก้อนเข้า pipe)
        $rel = $idx | Where-Object { $_.lts -and ($_.files -contains "win-$Arch-msi") } | Select-Object -First 1
    } catch { Bad "อ่านรายชื่อเวอร์ชัน Node.js ไม่ได้: $($_.Exception.Message)" }
    if ($rel) {
        $ver = $rel.version
        $f = Get-File "https://nodejs.org/dist/$ver/node-$ver-$Arch.msi" "node-$ver-$Arch.msi"
        if ($f) {
            Say "… กำลังติดตั้ง Node.js $ver (Windows จะถามสิทธิ์ผู้ดูแลเครื่อง — กด Yes)"
            Invoke-Installer 'msiexec.exe' @('/i', "`"$f`"", '/passive', '/norestart') -Admin | Out-Null
            $Node = Find-Node
        }
    }
}
if ($Node) { Ok "Node.js: $Node" } else { Bad 'ติดตั้ง Node.js ไม่สำเร็จ — ลงเองจาก https://nodejs.org (โปรแกรมยังใช้ได้ แต่ข้ามการทดลองรันสคริปต์)' }
$Summary['Node.js'] = [bool]$Node

Step 'Ollama (ตัวรันโมเดล AI ในเครื่อง)'
$Ollama = Find-Ollama
if (-not $Ollama) {
    Install-Winget 'Ollama.Ollama'
    $Ollama = Find-Ollama
}
if (-not $Ollama) {
    $f = Get-File 'https://ollama.com/download/OllamaSetup.exe' 'OllamaSetup.exe'
    if ($f) {
        Say '… กำลังติดตั้ง Ollama'
        Invoke-Installer $f @('/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART') | Out-Null
        $Ollama = Find-Ollama
    }
}
if ($Ollama) { Ok "Ollama: $Ollama" } else { Bad 'ติดตั้ง Ollama ไม่สำเร็จ — ลงเองจาก https://ollama.com (โหมดสร้างเร็วที่ไม่ใช้ AI ยังใช้ได้)' }
$Summary['Ollama'] = [bool]$Ollama

# ---------------------------------------------------------------- โมเดล AI
$cfg = $null
try { $cfg = Get-Content -Raw -Encoding UTF8 -Path (Join-Path $Root 'agent\config.json') | ConvertFrom-Json } catch { Warn "อ่าน agent\config.json ไม่ได้: $($_.Exception.Message)" }
$Api = 'http://127.0.0.1:11434'
if ($cfg -and $cfg.ollama) { $Api = ([string]$cfg.ollama).TrimEnd('/') }
$keys = @('planner', 'reviewer')
if ($Edition -eq 'v2') { $keys += 'assist_model', 'chat_model', 'edit_model' }   # v2: Copilot / แชท / Ctrl+I (ว่าง = ใช้ตัวอื่นแทน)
$Want = @()
foreach ($k in $keys) {
    $v = if ($cfg) { [string]$cfg.$k } else { '' }
    if ($v -and $Want -notcontains $v) { $Want += $v }
}

$script:Have = @()
function Read-Ollama {
    try {
        $r = Invoke-RestMethod -Uri "$Api/api/tags" -TimeoutSec 3 -UseBasicParsing
        $script:Have = @($r.models | ForEach-Object { [string]$_.name })
        return $true
    } catch { return $false }
}
function Full-Name([string]$m) { if ($m.Contains(':')) { $m } else { "$m`:latest" } }
function Has-Model([string]$m) { @($script:Have | ForEach-Object { Full-Name $_ }) -contains (Full-Name $m) }
function In-AiDir([string]$m) {
    $n, $tag = (Full-Name $m).Split(':', 2)
    if (-not $n.Contains('/')) { $n = "library/$n" }
    Test-Path (Join-Path $AiDir ("manifests\registry.ollama.ai\$n\$tag" -replace '/', '\'))
}

Step "โมเดล AI ($($Want -join ', '))"
$Summary['โมเดล AI'] = $null                      # $null = ข้าม
if ($SkipModels) {
    Warn 'ข้าม (-SkipModels) — รัน install.bat ใหม่เมื่อพร้อมโหลด'
} elseif (-not $Ollama) {
    Warn 'ข้าม — ยังไม่มี Ollama'
} else {
    $Summary['โมเดล AI'] = $false
    $UseAi = Test-Path (Join-Path $AiDir 'manifests')
    if ($UseAi) {
        $env:OLLAMA_MODELS = $AiDir            # ใช้โมเดลในโฟลเดอร์ AI\ ข้าง ๆ (ไม่ต้องโหลดใหม่) — start.bat ก็ตั้งแบบเดียวกัน
        Ok "ใช้โมเดลในโฟลเดอร์ $AiDir"
    }
    if ((Read-Ollama) -and $UseAi) {
        # Ollama ที่เปิดอยู่ (เช่นไอคอนถาดที่เปิดเองหลังติดตั้ง) ดูโฟลเดอร์อื่น → ปิดแล้วเปิดใหม่ให้ดู AI\
        $miss = @($Want | Where-Object { (In-AiDir $_) -and -not (Has-Model $_) })
        if ($miss.Count) {
            Say '… Ollama ที่เปิดอยู่ใช้โฟลเดอร์โมเดลอื่น — ปิดแล้วเปิดใหม่ให้ใช้ AI\'
            Get-Process -Name 'ollama app', 'ollama' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
            Start-Sleep -Seconds 2
        }
    }
    if (-not (Read-Ollama)) {
        Say '… เปิด Ollama'
        Start-Process -FilePath $Ollama -ArgumentList 'serve' -WindowStyle Hidden
        for ($i = 0; $i -lt 30 -and -not (Read-Ollama); $i++) { Start-Sleep -Seconds 1 }
    }
    if (-not (Read-Ollama)) {
        Bad "ต่อ Ollama ที่ $Api ไม่ได้ — เปิดโปรแกรม Ollama เองแล้วรัน install.bat ใหม่"
    } else {
        try {
            $gb = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
            if ($gb -lt 16) { Warn "เครื่องนี้มี RAM $gb GB — โมเดล 35B ต้องใช้ 16 GB ขึ้นไป (ช้ามาก/เปิดไม่ขึ้น) · โหมดสร้างเร็วที่ไม่ใช้ AI ใช้ได้ปกติ" }
        } catch {}
        $failed = @()
        foreach ($m in $Want) {
            if (Has-Model $m) { Ok "$m — มีแล้ว"; continue }
            Say "… ollama pull $m  (โมเดล 35B ~21-23 GB ใช้เวลานาน — หยุดกลางทางแล้วรันใหม่ได้ โหลดต่อจากเดิม)"
            & $Ollama pull $m
            if ($LASTEXITCODE -eq 0) { Ok "$m — โหลดเสร็จ" } else { Bad "$m — โหลดไม่สำเร็จ"; $failed += $m }
        }
        $Summary['โมเดล AI'] = ($failed.Count -eq 0)
    }
}

# ---------------------------------------------------------------- ทางลัด + เปิดโปรแกรม
if (-not $NoShortcut) {
    Step 'ทางลัดบนเดสก์ท็อป'
    try {
        $desk = [Environment]::GetFolderPath('Desktop')
        $lnk = Join-Path $desk "$Name.lnk"
        $sh = New-Object -ComObject WScript.Shell
        $s = $sh.CreateShortcut($lnk)
        $s.TargetPath = Join-Path $Root 'start.bat'
        $s.WorkingDirectory = $Root
        $s.Description = "$Name — สร้างแอดออน Minecraft Bedrock"
        $icon = Join-Path $Root 'agent\app.ico'
        if (Test-Path $icon) { $s.IconLocation = "$icon,0" }
        $s.Save()
        Ok $lnk
        $Summary['ทางลัด'] = $true
    } catch {
        Bad "ทำทางลัดไม่ได้: $($_.Exception.Message)"
        $Summary['ทางลัด'] = $false
    }
}

Step 'สรุป'
foreach ($k in $Summary.Keys) { if ($null -eq $Summary[$k]) { Say "· $k — ข้าม" } elseif ($Summary[$k]) { Ok $k } else { Bad $k } }
if (Test-Path $Tmp) { Remove-Item -Recurse -Force $Tmp -ErrorAction SilentlyContinue }

if ($NoLaunch) { return }
if (-not $Py) {
    Bad 'ยังไม่มี Python — เปิดโปรแกรมไม่ได้'
    return
}
Write-Host ''
Ok "เปิด $Name (ครั้งต่อไปดับเบิลคลิก start.bat หรือทางลัดบนเดสก์ท็อป)"
Start-Process -FilePath (Join-Path $Root 'start.bat') -WorkingDirectory $Root
