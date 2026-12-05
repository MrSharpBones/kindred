# Starts an installed Kindred on Windows without opening a window and checks that it answers.
# The AI model isn't downloaded in CI (no graphics card, 6 GB), so only speech recognition
# is expected to become ready.  Usage: smoke-test.ps1 APP_DIR
param([Parameter(Mandatory)] [string]$App)
$ErrorActionPreference = 'Stop'

$env:ELENA_NO_BROWSER = '1'
$log = Join-Path $env:RUNNER_TEMP 'kindred.log'
$err = Join-Path $env:RUNNER_TEMP 'kindred.err.log'
$py = Join-Path $App '.venv\Scripts\python.exe'
$p = Start-Process -FilePath $py -ArgumentList 'server.py' -WorkingDirectory $App -PassThru `
    -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError $err

function Show-Log { Get-Content $log, $err -ErrorAction SilentlyContinue }

try {
    $status = $null
    foreach ($i in 1..150) {
        try { $status = Invoke-RestMethod http://127.0.0.1:8765/api/status -TimeoutSec 3 } catch { }
        if ($status -and $status.stt -eq 'ready') { break }
        if ($p.HasExited) { Write-Host 'Kindred exited early:'; Show-Log; exit 1 }
        Start-Sleep -Seconds 2
    }
    Write-Host "status: $($status | ConvertTo-Json -Compress)"
    if (-not $status -or $status.stt -ne 'ready') { Write-Host 'Speech recognition never became ready'; Show-Log; exit 1 }

    $page = Invoke-WebRequest http://127.0.0.1:8765/ -UseBasicParsing
    if ($page.Content -notmatch '<title>Kindred</title>') { Write-Host "The page didn't load"; exit 1 }
    $opts = Invoke-RestMethod http://127.0.0.1:8765/api/options
    foreach ($lang in 'es', 'en', 'fr') {
        if (-not ($opts.languages | Where-Object { $_.code -eq $lang })) { Write-Host "Language $lang missing from /api/options"; exit 1 }
    }
    $want = (Get-Content (Join-Path $App 'VERSION') -TotalCount 1).Trim()
    if ($opts.app_version -ne $want) { Write-Host "/api/options reports version '$($opts.app_version)', not $want"; exit 1 }
    if (Select-String -Path $log, $err -Pattern 'Traceback|Exception in ASGI' -Quiet) {
        Write-Host "Errors in Kindred's log:"; Show-Log; exit 1
    }
    Write-Host 'Kindred started and answered correctly.'
}
finally {
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }
}
