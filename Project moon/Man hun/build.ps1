# แพ็ก Manhunt_BP เป็น Manhunt.mcaddon (ใช้ / ในชื่อไฟล์ใน zip เพื่อให้ import ได้ทุกแพลตฟอร์ม)
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem

$root = $PSScriptRoot
$out = Join-Path $root "Manhunt.mcaddon"
if (Test-Path $out) { Remove-Item $out }

$zip = [System.IO.Compression.ZipFile]::Open($out, "Create")
try {
    Get-ChildItem (Join-Path $root "Manhunt_BP") -Recurse -File | ForEach-Object {
        $entry = $_.FullName.Substring($root.Length + 1).Replace("\", "/")
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $_.FullName, $entry) | Out-Null
    }
} finally {
    $zip.Dispose()
}
Write-Host "Built $out"
