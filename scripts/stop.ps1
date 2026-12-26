param([string]$Root = 'D:\MaiBot')
$ErrorActionPreference = 'Stop'
& "$Root\env\Scripts\maibot.exe" host shutdown -d "$Root\instance"
exit $LASTEXITCODE
