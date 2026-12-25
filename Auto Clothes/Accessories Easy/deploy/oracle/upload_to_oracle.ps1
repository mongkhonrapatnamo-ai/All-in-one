# =====================================================================
#  upload_to_oracle.ps1 — ส่ง AddonWeb ขึ้นเซิร์ฟเวอร์ Oracle Cloud แล้วติดตั้ง/อัปเดตให้
#  (ดูขั้นตอนเต็มใน "วิธีเปิดเว็บบน Oracle Cloud.txt" ที่โฟลเดอร์ AddonWeb)
#
#  ครั้งแรก (ย้ายบัญชี/ไฟล์ของทุกคนจากคอมขึ้นไปด้วย):
#    powershell -ExecutionPolicy Bypass -File deploy\oracle\upload_to_oracle.ps1 -Ip 1.2.3.4 -Key C:\keys\oracle.key -Domain moonveil.duckdns.org -DuckToken xxxx -Owner plateen -FirstTime
#  ครั้งต่อไป (แก้โค้ดแล้วอยากอัปเดต — บัญชี/ไฟล์บนเซิร์ฟเวอร์ไม่ถูกทับ):
#    powershell -ExecutionPolicy Bypass -File deploy\oracle\upload_to_oracle.ps1 -Ip 1.2.3.4 -Key C:\keys\oracle.key -Domain moonveil.duckdns.org
# =====================================================================
param(
  [Parameter(Mandatory = $true)][string]$Ip,
  [Parameter(Mandatory = $true)][string]$Key,
  [Parameter(Mandatory = $true)][string]$Domain,
  [string]$DuckToken = "",
  [string]$Owner = "",
  [string]$User = "ubuntu",
  [switch]$FirstTime,
  [switch]$DryRun          # แค่แพ็กไฟล์ดู ไม่ส่ง
)
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
if (-not (Test-Path $Key)) { throw "ไม่พบไฟล์กุญแจ SSH: $Key" }
if (-not (Get-Command ssh -ErrorAction SilentlyContinue)) { throw "ไม่พบคำสั่ง ssh — Windows 10/11: Settings > Apps > Optional features > OpenSSH Client" }

# กุญแจ SSH ต้องอ่านได้แค่เรา (ไม่งั้น ssh ไม่ยอมใช้)
icacls $Key /inheritance:r /grant:r "$($env:USERNAME):R" | Out-Null

# [1] รวมไฟล์ที่จะส่ง (ไม่เอาโมเดล/แอดออนของเครื่องนี้ ไม่เอา backup)
$Stage = Join-Path $env:TEMP "addonweb_upload"
if (Test-Path $Stage) { Remove-Item -Recurse -Force $Stage }
New-Item -ItemType Directory -Force $Stage | Out-Null
robocopy "$Root\app" "$Stage\app" /E /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
robocopy "$Root\deploy" "$Stage\deploy" /E /NFL /NDL /NJH /NJS /NP | Out-Null
# ไฟล์ player ของเกมรุ่นล่าสุดในเครื่องนี้ -> ให้ตู้เสื้อผ้าบนเซิร์ฟเวอร์ใช้ (เซิร์ฟเวอร์ไม่มีเกม)
if (Test-Path "$Root\data\vanilla\player.bp.json") {
  Copy-Item "$Root\data\vanilla\player*.json" "$Stage\app\templates\vanilla\" -Force
}
if ($FirstTime -and (Test-Path "$Root\data\public")) {
  Write-Host "รวมบัญชี + ไฟล์ของทุกคน (data\public) ไปด้วย..."
  robocopy "$Root\data\public" "$Stage\data\public" /E /XF public_url.txt /NFL /NDL /NJH /NJS /NP | Out-Null
}
# สคริปต์ .sh ต้องขึ้นบรรทัดแบบ Linux
Get-ChildItem "$Stage\deploy" -Recurse -Filter *.sh | ForEach-Object {
  $t = [IO.File]::ReadAllText($_.FullName) -replace "`r`n", "`n"
  [IO.File]::WriteAllText($_.FullName, $t, (New-Object Text.UTF8Encoding($false)))
}
# zip ด้วย Python (ชื่อไฟล์ภาษาไทยไม่เพี้ยน — tar ของ Windows ทำชื่อไทยพัง)
$Zip = Join-Path $env:TEMP "addonweb.zip"
if (Test-Path $Zip) { Remove-Item -Force $Zip }
python -I -c "import shutil,sys; shutil.make_archive(sys.argv[1][:-4], 'zip', sys.argv[2])" $Zip $Stage
if ($LASTEXITCODE -ne 0) { throw "บีบไฟล์ไม่สำเร็จ (ต้องมี Python ในเครื่อง)" }
Write-Host ("ขนาดไฟล์ที่ส่ง: {0:N1} MB" -f ((Get-Item $Zip).Length / 1MB))
if ($DryRun) { Write-Host "DryRun: แพ็กไว้ที่ $Zip (ยังไม่ส่ง)"; return }

# [2] ส่งขึ้นเซิร์ฟเวอร์ + ติดตั้ง
$Opt = @("-i", $Key, "-o", "StrictHostKeyChecking=accept-new")
scp @Opt $Zip "$User@${Ip}:addonweb.zip"
if ($LASTEXITCODE -ne 0) { throw "ส่งไฟล์ไม่สำเร็จ — เช็ก IP / ไฟล์กุญแจ / พอร์ต 22 ใน Security List" }
$Remote = "mkdir -p ~/AddonWeb && python3 -m zipfile -e ~/addonweb.zip ~/AddonWeb && rm ~/addonweb.zip && bash ~/AddonWeb/deploy/oracle/setup.sh '$Domain' '$DuckToken' '$Owner'"
ssh @Opt "$User@$Ip" $Remote
if ($LASTEXITCODE -ne 0) { throw "ติดตั้งบนเซิร์ฟเวอร์ไม่สำเร็จ (ดูข้อความด้านบน)" }
Remove-Item -Recurse -Force $Stage, $Zip
Write-Host ""
Write-Host "เสร็จ! ลิงก์ถาวร: https://$Domain   (หน้าผู้ดูแล: https://$Domain/owner)"
