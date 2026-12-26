param([string]$Root = 'D:\MaiBot')
$ErrorActionPreference = 'Stop'
& "$Root\env\Scripts\maibot.exe" host shutdown -d "$Root\instance"
if ($LASTEXITCODE -ne 0) { throw 'Failed to stop MaiBot' }
for ($i = 0; $i -lt 30; $i++) {
    if (!(Get-NetTCPConnection -State Listen -LocalPort 8001 -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Seconds 1
}
if ($i -eq 30) { throw 'MaiBot is still running' }
if (Test-Path "$Root\embedding\enabled") {
    & "$PSScriptRoot\embedding-server.ps1" -Root $Root -Stop
}
