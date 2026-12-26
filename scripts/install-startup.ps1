param([string]$Root = 'D:\MaiBot')
$ErrorActionPreference = 'Stop'
$run = Join-Path $Root 'launcher'
New-Item -ItemType Directory -Force -Path $run | Out-Null
foreach ($name in 'start.ps1','check_scope.py','embedding-server.ps1') {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $name) -Destination $run -Force
}
$startup = [Environment]::GetFolderPath('Startup')
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut((Join-Path $startup 'DSH-MaiBot.lnk'))
$link.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
$link.Arguments = "-NoProfile -WindowStyle Hidden -File ""$run\start.ps1"" -Root ""$Root"""
$link.WorkingDirectory = $Root
$link.Save()
