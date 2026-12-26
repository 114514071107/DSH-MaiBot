param([string]$Root = 'D:\MaiBot')
$ErrorActionPreference = 'Stop'
$instance = Join-Path $Root 'instance'
$core = Join-Path $Root 'MaiBot'
$python = Join-Path $Root 'env\Scripts\python.exe'
$env:PYTHONUTF8 = '1'
$env:MAIBOT_INSTANCE_DIR = $instance
if (Get-NetTCPConnection -State Listen -LocalPort 8001 -ErrorAction SilentlyContinue) {
    throw 'Port 8001 already in use'
}
& $python "$PSScriptRoot\check_scope.py" $instance
if ($LASTEXITCODE -ne 0) { throw 'Private scope check failed' }
if (Test-Path "$Root\embedding\enabled") {
    & "$PSScriptRoot\embedding-server.ps1" -Root $Root
}
Start-Process -WindowStyle Hidden -FilePath $python -ArgumentList '-X','utf8','bot.py' -WorkingDirectory $core -RedirectStandardOutput "$instance\out.log" -RedirectStandardError "$instance\err.log"
