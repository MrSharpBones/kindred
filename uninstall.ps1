<#
  Kindred uninstaller for Windows. Run it with "Uninstall Kindred.bat".

  It removes:
    - the desktop and Start-menu shortcuts
    - Kindred's private Python environment (.venv)
  It asks before removing:
    - your conversations, memories and settings (sessions\, memories\, logs\, config.json, companion\)
    - the speech-recognition model it downloaded
    - the Kindred folder itself, if the one-line installer put it in %LOCALAPPDATA%\Kindred

  It leaves Python, LM Studio and the AI model alone, because other programs may use them.
  The end of this script explains how to remove those too.

  Options: -Yes  answer yes to every question (this deletes your conversations too)
#>
param([switch]$Yes)

& {
$ErrorActionPreference = 'Stop'
$App = $PSScriptRoot

function Ask($question) {
    if ($Yes) { return $true }
    $a = Read-Host "$question [y/N]"
    return ($a -and $a.Trim().ToLower().StartsWith('y'))
}
function Ok($text)   { Write-Host "   OK  $text" -ForegroundColor Green }
function Info($text) { Write-Host "       $text" -ForegroundColor Gray }
function Warn($text) { Write-Host "   !!  $text" -ForegroundColor Yellow }

# Removes a file or folder, trying again for a few seconds if something (such as
# Windows search indexing a new shortcut) still has it open. If it stays locked,
# says so and carries on, so the rest of Kindred is still removed.
function Remove-Retry($path, $done) {
    for ($i = 1; $i -le 5; $i++) {
        try { Remove-Item $path -Recurse -Force -ErrorAction Stop; Ok $done; return }
        catch { if ($i -lt 5) { Start-Sleep -Seconds 1 } else { Warn "Couldn't remove $path ($($_.Exception.Message)). Delete it by hand later." } }
    }
}

Write-Host ''
Write-Host '  Kindred uninstaller' -ForegroundColor White
Write-Host ''
Info "Kindred is in $App"
Write-Host ''
if (-not (Ask 'Remove Kindred from this computer?')) { Info 'Nothing was changed.'; return }

# Kindred must not be running, or its files are locked.
Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.ExecutablePath -like (Join-Path $App '.venv\*') } |
    ForEach-Object {
        Info 'Closing Kindred...'
        Stop-Process -Id $_.ProcessId -ErrorAction SilentlyContinue
    }
Start-Sleep -Seconds 1

# Shortcuts: only remove ones that point at this copy of Kindred.
$sh = New-Object -ComObject WScript.Shell
$desk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Kindred.lnk'
if ((Test-Path $desk) -and ($sh.CreateShortcut($desk).TargetPath -like "$App\*")) {
    Remove-Retry $desk 'Removed the desktop shortcut'
}
$menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Kindred'
$menuLnk = Join-Path $menu 'Kindred.lnk'
if ((Test-Path $menuLnk) -and ($sh.CreateShortcut($menuLnk).TargetPath -like "$App\*")) {
    Remove-Retry $menu 'Removed the Start-menu entry'
}

$venv = Join-Path $App '.venv'
if (Test-Path $venv) { Remove-Retry $venv 'Removed the Python environment' }
Get-ChildItem $App -Recurse -Directory -Filter __pycache__ -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

$mine = @('sessions', 'memories', 'logs', 'config.json', 'companion') | ForEach-Object { Join-Path $App $_ } |
    Where-Object { Test-Path $_ }
if ($mine) {
    Write-Host ''
    Info 'Your conversations, what each person remembers about you, and your settings are still here.'
    if (Ask 'Delete them too? This can''t be undone.') {
        $mine | Remove-Item -Recurse -Force
        Ok 'Deleted your conversations, memories and settings'
    } else { Info 'Kept them. Reinstalling Kindred in this folder picks them up again.' }
}

$hf = Join-Path $env:USERPROFILE '.cache\huggingface\hub'
$whisper = Get-ChildItem $hf -Directory -Filter 'models--Systran--faster-whisper-*' -ErrorAction SilentlyContinue
if ($whisper) {
    Write-Host ''
    if (Ask 'Delete the speech-recognition model (about 0.5 GB)? Other apps that use Whisper would download it again.') {
        $whisper | Remove-Item -Recurse -Force
        Ok 'Deleted the speech-recognition model'
    }
}

$web = Join-Path $env:LOCALAPPDATA 'Kindred'
if ($App -eq $web -and -not (Get-ChildItem $App -Directory | Where-Object { $_.Name -in 'sessions', 'memories' })) {
    Write-Host ''
    if (Ask "Delete the Kindred folder itself ($App)?") {
        # The batch file running this script lives inside the folder, so remove it after we exit.
        Start-Process cmd -ArgumentList "/c timeout /t 2 >nul & rmdir /s /q `"$App`"" -WindowStyle Hidden
        Ok 'The Kindred folder will be removed when this window closes'
    }
}

Write-Host ''
Write-Host 'Kindred has been removed.' -ForegroundColor Green
Write-Host ''
Info 'Left in place, in case other programs use them:'
Info '  - The AI model: in LM Studio, open My Models and delete google/gemma-4-e4b (about 6 GB).'
Info '  - LM Studio and Python: Windows Settings > Apps > Installed apps.'
Info '    If you installed LM Studio''s background service (-Headless), run'
Info '    "%USERPROFILE%\.lmstudio\bin\lms.exe daemon down" and delete the .lmstudio folder.'
}
