param([string]$Root = 'D:\MaiBot', [switch]$Stop)
$ErrorActionPreference = 'Stop'
$dir = Join-Path $Root 'embedding'
$server = Get-ChildItem -LiteralPath "$dir\bin" -Recurse -File -Filter 'llama-server.exe'
if (@($server).Count -ne 1) { throw 'Expected a single CPU llama-server.exe' }
$model = 'Qwen3-Embedding-0.6B-Q8_0'
$listen = Get-NetTCPConnection -State Listen -LocalPort 8091 -ErrorAction SilentlyContinue
$record = "$dir\server.pid"
if ($listen) {
    $proc = Get-Process -Id $listen.OwningProcess
    if ($listen.LocalAddress -ne '127.0.0.1' -or $proc.Path -ne $server.FullName -or
        !(Test-Path $record) -or $proc.Id -ne [int](Get-Content $record)) {
        throw 'Port 8091 is owned by another service'
    }
    if ($Stop) {
        Stop-Process -InputObject $proc
        $proc.WaitForExit(15000) | Out-Null
        return
    }
} elseif ($Stop) {
    return
} else {
    $params = @('-m', "$model.gguf", '--alias', $model, '--host', '127.0.0.1', '--port', '8091',
                '--embedding', '--pooling', 'last', '-ngl', '0', '-t', '8', '-tb', '8',
                '-c', '8192', '-b', '8192', '-ub', '8192', '-np', '1', '--no-webui')
    $proc = Start-Process -FilePath $server.FullName -WindowStyle Hidden -WorkingDirectory $dir -ArgumentList $params -PassThru -RedirectStandardOutput "$dir\out.log" -RedirectStandardError "$dir\err.log"
    $proc.Id | Set-Content -LiteralPath $record
}
for ($attempt = 0; $attempt -lt 60; $attempt++) {
    if ($proc.HasExited) { throw 'Embedding service exited. Check embedding\err.log' }
    try {
        $state = Invoke-RestMethod 'http://127.0.0.1:8091/health' -TimeoutSec 2
        if ($state.status -eq 'ok') { return }
    } catch { Start-Sleep -Milliseconds 500 }
}
throw 'Embedding service failed to become ready'
