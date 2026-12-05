<#
  Kindred installer for Windows.

  Two ways to run it:
    1. Double-click "Install Kindred.bat" in a downloaded copy of Kindred.
    2. Paste this into PowerShell, which downloads Kindred to %LOCALAPPDATA%\Kindred:
         irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1 | iex
       To pass options this way, use:
         & ([scriptblock]::Create((irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1))) -DryRun

  What it does (each step is skipped if it's already done, so it's safe to run again):
    - checks your computer (Windows, memory, graphics card, disk space)
    - installs Python 3.12 and LM Studio with winget, if you don't have them
    - creates a private Python environment (.venv) and installs Kindred's packages into it
    - downloads the AI model (about 6 GB) and the speech-recognition model (about 0.5 GB)
    - adds Kindred to your desktop and Start menu

  It doesn't need administrator rights. Everything is installed for your user only.

  Options:
    -Yes            don't ask before starting
    -NoShortcuts    don't create desktop or Start-menu shortcuts
    -SkipModels     don't download the AI or speech models now
    -Headless       install LM Studio's background service (llmster) instead of the desktop app
    -DryRun         only check and report what would be done; change nothing
    -NoLaunch       don't offer to start Kindred at the end

  The one-liner installs the latest release (kindred.zip from the project's Releases page).

  Environment: KINDRED_HOME (where the one-liner installs), KINDRED_SOURCE_URL (the .zip to
  download Kindred from, instead of the latest release).
#>
param(
    [switch]$Yes,
    [switch]$NoShortcuts,
    [switch]$SkipModels,
    [switch]$Headless,
    [switch]$DryRun,
    [switch]$NoLaunch,
    [Parameter(ValueFromRemainingArguments = $true)] [string[]]$Unknown
)

# Everything runs inside this script block so that, when piped into "iex", nothing leaks into
# the user's PowerShell session and an error never closes their window.
& {
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # Invoke-WebRequest is far faster without the progress bar

$ReleaseZip = 'https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.zip'
$MainZip    = 'https://github.com/MrSharpBones/kindred/archive/refs/heads/main.zip'   # if there's no release yet
$RepoZip   = if ($env:KINDRED_SOURCE_URL) { $env:KINDRED_SOURCE_URL } else { $ReleaseZip }
$WebHome   = if ($env:KINDRED_HOME) { $env:KINDRED_HOME } else { Join-Path $env:LOCALAPPDATA 'Kindred' }
$MinPy     = [version]'3.11'
$MaxPy     = [version]'3.14'                # exclusive: the speech packages don't support 3.14 yet
$NeedGB    = 10                             # model ~6.3 GB + packages ~1.5 GB + speech ~0.5 GB + room

function Say($text, $color = 'Gray') { Write-Host $text -ForegroundColor $color }
function Step($text) { Write-Host ''; Write-Host "== $text" -ForegroundColor Cyan }
function Ok($text)   { Write-Host "   OK  $text" -ForegroundColor Green }
function Warn($text) { Write-Host "   !   $text" -ForegroundColor Yellow }
function Info($text) { Write-Host "       $text" -ForegroundColor Gray }
function Fail($text) { throw [System.Exception]::new($text) }

function Ask($question, $default = $true) {
    if ($Yes) { return $true }
    $hint = if ($default) { '[Y/n]' } else { '[y/N]' }
    $a = Read-Host "$question $hint"
    if ([string]::IsNullOrWhiteSpace($a)) { return $default }
    return $a.Trim().ToLower().StartsWith('y')
}

function Refresh-Path {
    $m = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $u = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$m;$u"
}

function Have-Winget { [bool](Get-Command winget -ErrorAction SilentlyContinue) }

function Winget-Install($id, $what) {
    if (-not (Have-Winget)) {
        Fail "winget isn't available, so $what can't be installed automatically. Install `"App Installer`" from the Microsoft Store, or install $what by hand, then run this again."
    }
    Info "Installing $what with winget. This can take a few minutes..."
    $wargs = @('install', '--id', $id, '--exact', '--source', 'winget', '--silent',
              '--accept-package-agreements', '--accept-source-agreements', '--disable-interactivity')
    if ($id -like 'Python.*') { $wargs += @('--scope', 'user') }
    & winget @wargs
    # 0 = installed; 0x8A15002B / 0x8A150061 = already installed, nothing newer
    if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne -1978335189 -and $LASTEXITCODE -ne -1978335135) {
        Fail "winget couldn't install $what (code $LASTEXITCODE). Install it by hand, then run this again."
    }
    Refresh-Path
}

# --- Python --------------------------------------------------------------------------------

function Test-Python($exe, [string[]]$pre = @()) {
    # Returns the version if $exe is a real, supported Python; otherwise $null.
    # (Windows has "python.exe" stubs that open the Microsoft Store instead of running Python.)
    try {
        $out = & $exe @pre -c "import sys; print('%d.%d.%d' % sys.version_info[:3])" 2>$null
        if ($LASTEXITCODE -ne 0 -or -not $out) { return $null }
        $v = [version]("$out".Trim())
        if ($v -ge $MinPy -and $v -lt $MaxPy) { return $v }
    } catch { }
    return $null
}

function Find-Python {
    $candidates = @()
    foreach ($ver in '312', '313', '311') {
        $candidates += ,@((Join-Path $env:LOCALAPPDATA "Programs\Python\Python$ver\python.exe"), @())
        $candidates += ,@((Join-Path $env:ProgramFiles "Python$ver\python.exe"), @())
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($ver in '3.12', '3.13', '3.11') { $candidates += ,@('py', @("-$ver")) }
    }
    if (Get-Command python -ErrorAction SilentlyContinue) { $candidates += ,@('python', @()) }
    foreach ($c in $candidates) {
        $exe, $pre = $c
        if ($exe -ne 'py' -and $exe -ne 'python' -and -not (Test-Path $exe)) { continue }
        $v = Test-Python $exe $pre
        if ($v) { return @{ Exe = $exe; Pre = $pre; Version = $v } }
    }
    return $null
}

# --- LM Studio -----------------------------------------------------------------------------

function LMStudio-Home {
    $pointer = Join-Path $env:USERPROFILE '.lmstudio-home-pointer'
    if (Test-Path $pointer) {
        $p = (Get-Content $pointer -Raw).Trim()
        if ($p) { return $p }
    }
    return (Join-Path $env:USERPROFILE '.lmstudio')
}

function Find-Lms {
    $c = Join-Path (LMStudio-Home) 'bin\lms.exe'
    if (Test-Path $c) { return $c }
    $cmd = Get-Command lms -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

function Find-LMStudioApp {
    foreach ($p in @(
        (Join-Path $env:LOCALAPPDATA 'Programs\LM Studio\LM Studio.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\lm-studio\LM Studio.exe'),
        (Join-Path $env:ProgramFiles 'LM Studio\LM Studio.exe'))) {
        if (Test-Path $p) { return $p }
    }
    return $null
}

function Wait-ForLms($seconds) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        $l = Find-Lms
        if ($l) { return $l }
        Start-Sleep -Seconds 2
    }
    return $null
}

# --- Hardware ------------------------------------------------------------------------------

function Get-VramGB {
    # Win32_VideoController caps memory at 4 GB, so read the driver's 64-bit value instead.
    $best = 0; $name = $null
    $key = 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
    Get-ChildItem $key -ErrorAction SilentlyContinue | ForEach-Object {
        $p = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
        $bytes = $p.'HardwareInformation.qwMemorySize'
        if ($bytes -is [byte[]]) { $bytes = [BitConverter]::ToUInt64($bytes, 0) }
        if ($bytes -and [double]$bytes -gt $best) { $best = [double]$bytes; $name = $p.DriverDesc }
    }
    return @{ GB = [math]::Round($best / 1GB, 1); Name = $name }
}

function Free-GB($path) {
    $root = [IO.Path]::GetPathRoot((Resolve-Path $path).Path)
    $d = Get-PSDrive -Name $root.Substring(0, 1) -ErrorAction SilentlyContinue
    if ($d) { return [math]::Round($d.Free / 1GB, 1) }
    return $null
}

function Read-Settings($app) {
    $s = @{ model = 'google/gemma-4-e4b'; whisper = 'small' }
    foreach ($f in @('config.example.json', 'config.json')) {
        $p = Join-Path $app $f
        if (Test-Path $p) {
            try {
                $j = Get-Content $p -Raw -Encoding UTF8 | ConvertFrom-Json
                if ($j.lmstudio.model) { $s.model = $j.lmstudio.model }
                if ($j.whisper.model)  { $s.whisper = $j.whisper.model }
            } catch { Warn "Couldn't read $f; using the defaults." }
        }
    }
    return $s
}

function New-Shortcut($lnk, $target, $workdir, $icon) {
    $sh = New-Object -ComObject WScript.Shell
    $s = $sh.CreateShortcut($lnk)
    $s.TargetPath = $target
    $s.WorkingDirectory = $workdir
    $s.Description = 'Kindred: practise languages by talking'
    if ($icon -and (Test-Path $icon)) { $s.IconLocation = $icon }
    $s.Save()
}

# ===========================================================================================

try {
    if ($Unknown) { Fail "Unknown option: $($Unknown -join ' '). See the top of install.ps1 for the options." }
    Write-Host ''
    Write-Host '  Kindred installer' -ForegroundColor White
    Write-Host '  Practise a language by talking to people who remember you.' -ForegroundColor DarkGray
    if ($DryRun) { Write-Host '  Dry run: nothing will be changed.' -ForegroundColor Yellow }

    # --- 1. Where is Kindred? --------------------------------------------------------------
    $here = $PSScriptRoot
    $fromWeb = -not ($here -and (Test-Path (Join-Path $here 'server.py')))
    $App = if ($fromWeb) { $WebHome } else { $here }

    # --- 2. Check the computer -------------------------------------------------------------
    Step 'Checking your computer'
    if (-not [Environment]::Is64BitOperatingSystem) { Fail 'Kindred needs 64-bit Windows.' }
    $os = [Environment]::OSVersion.Version
    if ($os.Major -lt 10) { Fail 'Kindred needs Windows 10 or 11.' }
    $winName = if ($os.Build -ge 22000) { 'Windows 11' } else { 'Windows 10' }
    Ok "$winName (build $($os.Build)), 64-bit"

    $ramGB = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
    if ($ramGB -ge 16) { Ok "$ramGB GB of memory" }
    elseif ($ramGB -ge 8) { Warn "$ramGB GB of memory. That's enough, but close other big programs while you talk." }
    else { Warn "$ramGB GB of memory. That's less than the 8 GB Kindred needs; it may be very slow or fail to load." }

    $gpu = Get-VramGB
    if ($gpu.GB -ge 6) { Ok "$($gpu.Name), $($gpu.GB) GB of video memory" }
    elseif ($gpu.GB -ge 4) { Warn "$($gpu.Name), $($gpu.GB) GB of video memory. Kindred will work, but replies will be slower because part of the model runs on the processor." }
    else { Warn "No graphics card with enough memory was found. Kindred will run on the processor, so each reply may take 10-30 seconds." }

    $probe = if (Test-Path $App) { $App } else { $env:LOCALAPPDATA }
    $free = Free-GB $probe
    $freeHome = Free-GB $env:USERPROFILE
    $low = @($free, $freeHome) | Where-Object { $_ -ne $null } | Measure-Object -Minimum
    if ($low.Count -and $low.Minimum -lt $NeedGB) {
        Warn "Only $($low.Minimum) GB free. Kindred needs about $NeedGB GB (mostly the AI model)."
        if (-not (Ask 'Carry on anyway?' $false)) { Fail 'Stopped. Free up some space and run this again.' }
    } else { Ok "$($low.Minimum) GB of free disk space" }

    $py = Find-Python
    $lms = Find-Lms
    $lmApp = Find-LMStudioApp
    $cfg0 = Read-Settings $(if (Test-Path $App) { $App } else { $env:TEMP })
    $haveModel = $false
    if ($lms) {
        try { $haveModel = @((& $lms ls --json 2>$null | ConvertFrom-Json) | ForEach-Object { $_.modelKey }) -contains $cfg0.model } catch { }
    }

    # --- 3. Show the plan and ask once -----------------------------------------------------
    Step 'Plan'
    if ($fromWeb) { Info "Download Kindred into $App" } else { Info "Install Kindred in $App" }
    if ($py) { Info "Use Python $($py.Version) (already installed)" }
    else     { Info 'Install Python 3.12 from python.org, with winget (for you only, no admin needed)' }
    if ($lms) { Info 'Use LM Studio (already installed)' }
    elseif ($lmApp) { Info 'Open LM Studio once so it sets up its command-line tool' }
    elseif ($Headless) { Info "Install LM Studio's background service (llmster) from lmstudio.ai" }
    else { Info 'Install LM Studio from lmstudio.ai, with winget' }
    Info 'Create a private Python environment and install Kindred''s packages (~1.5 GB)'
    if (-not $SkipModels) {
        if ($haveModel) { Info "Use the AI model $($cfg0.model) (already downloaded)" }
        else { Info "Download the AI model $($cfg0.model) (~6 GB)" }
        Info 'Download the speech model (~0.5 GB) if it isn''t already there'
    }
    if (-not $NoShortcuts) { Info 'Add Kindred to your desktop and Start menu' }
    if (-not $py -or (-not $lms -and -not $lmApp -and -not $Headless)) {
        Info ''
        Info 'Installing with winget means you accept the licence terms of Python and LM Studio.'
    }
    if ($DryRun) { Write-Host ''; Say 'Dry run finished. Nothing was changed.' Yellow; return }
    Write-Host ''
    if (-not (Ask 'Go ahead?')) { Say 'Nothing was changed.'; return }

    # --- 4. Get Kindred's files ------------------------------------------------------------
    if ($fromWeb) {
        Step 'Downloading Kindred'
        $tmp = Join-Path $env:TEMP ("kindred-" + [guid]::NewGuid())
        New-Item -ItemType Directory $tmp | Out-Null
        try {
            $zip = Join-Path $tmp 'kindred.zip'
            try { Invoke-WebRequest -Uri $RepoZip -OutFile $zip -UseBasicParsing }
            catch {
                $code = 0
                if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
                if ($RepoZip -ne $ReleaseZip -or $code -ne 404) { throw }
                Info 'No release has been published yet, so this installs the latest code instead.'
                Invoke-WebRequest -Uri $MainZip -OutFile $zip -UseBasicParsing
            }
            Expand-Archive $zip -DestinationPath $tmp -Force
            $src = Get-ChildItem $tmp -Directory | Select-Object -First 1
            New-Item -ItemType Directory $App -Force | Out-Null
            # Copy over any earlier version. Your memories, sessions and config.json aren't in
            # the download, so they're left alone.
            Copy-Item (Join-Path $src.FullName '*') $App -Recurse -Force
        } finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
        Ok "Kindred is in $App"
    }
    $verFile = Join-Path $App 'VERSION'
    if (Test-Path $verFile) { Ok "Kindred version $((Get-Content $verFile -TotalCount 1).Trim())" }
    # Files from a downloaded zip are marked as "from the internet"; clear that so the launcher
    # doesn't show a security prompt every time.
    Get-ChildItem $App -Recurse -File -Include *.bat, *.ps1 -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -notlike '*\.venv\*' } | Unblock-File -ErrorAction SilentlyContinue

    $cfg = Read-Settings $App

    # --- 5. Python ---------------------------------------------------------------------------
    Step 'Python'
    if (-not $py) {
        Winget-Install 'Python.Python.3.12' 'Python 3.12'
        $py = Find-Python
        if (-not $py) { Fail 'Python was installed but can''t be found yet. Close this window, open a new one and run the installer again.' }
    }
    Ok "Python $($py.Version)"

    $venvPy = Join-Path $App '.venv\Scripts\python.exe'
    if (-not (Test-Path $venvPy) -or -not (Test-Python $venvPy)) {
        Info 'Creating the private environment (.venv)...'
        if (Test-Path (Join-Path $App '.venv')) { Remove-Item (Join-Path $App '.venv') -Recurse -Force }
        & $py.Exe @($py.Pre) -m venv (Join-Path $App '.venv')
        if ($LASTEXITCODE -ne 0) { Fail 'Couldn''t create the Python environment.' }
    }
    Info 'Installing Kindred''s packages. The first time this takes a few minutes...'
    & $venvPy -m pip install --upgrade pip --quiet --disable-pip-version-check
    & $venvPy -m pip install -r (Join-Path $App 'requirements.txt') --quiet --disable-pip-version-check
    if ($LASTEXITCODE -ne 0) { Fail 'Installing the packages failed. Check your internet connection and run this again.' }
    Ok 'Packages installed'

    # --- 6. LM Studio ------------------------------------------------------------------------
    Step 'LM Studio'
    if (-not $lms) {
        if ($Headless -and -not $lmApp) {
            Info "Installing llmster, LM Studio's background service..."
            $tmp = Join-Path $env:TEMP ("llmster-" + [guid]::NewGuid())
            New-Item -ItemType Directory $tmp | Out-Null
            try {
                $script = Join-Path $tmp 'install.ps1'
                Invoke-WebRequest -Uri 'https://lmstudio.ai/install.ps1' -OutFile $script -UseBasicParsing
                & powershell -NoProfile -ExecutionPolicy Bypass -File $script
            } finally { Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue }
            $lms = Find-Lms
        } else {
            if (-not $lmApp) {
                Winget-Install 'ElementLabs.LMStudio' 'LM Studio'
                $lmApp = Find-LMStudioApp
            }
            $lms = Find-Lms
            if (-not $lms -and $lmApp) {
                # LM Studio sets up its "lms" command the first time it opens.
                Info 'Opening LM Studio once so it can finish setting up. You can skip its welcome screens.'
                Start-Process $lmApp
                $lms = Wait-ForLms 180
            }
        }
        if (-not $lms) {
            Fail "LM Studio is installed, but its 'lms' tool isn't set up yet. Open LM Studio, go to Settings > Developer, choose 'Install lms CLI', then run this installer again."
        }
    }
    Ok "LM Studio's command-line tool: $lms"

    if (-not $SkipModels) {
        $have = @()
        try { $have = (& $lms ls --json 2>$null | ConvertFrom-Json) | ForEach-Object { $_.modelKey } } catch { }
        if ($have -contains $cfg.model) {
            Ok "The AI model $($cfg.model) is already downloaded"
        } else {
            Info "Downloading the AI model $($cfg.model) (~6 GB). This is the long part..."
            & $lms get $cfg.model -y
            if ($LASTEXITCODE -ne 0) {
                Fail "The model download didn't finish. Run this again to resume, or download '$($cfg.model)' in LM Studio's Discover tab."
            }
            Ok 'AI model downloaded'
        }
    }

    # --- 7. Speech recognition ---------------------------------------------------------------
    if (-not $SkipModels) {
        Step 'Speech recognition'
        Info "Fetching the Whisper '$($cfg.whisper)' model (skipped if you already have it)..."
        $code = "from faster_whisper import WhisperModel; WhisperModel('$($cfg.whisper)', device='cpu', compute_type='int8')"
        & $venvPy -c $code
        if ($LASTEXITCODE -ne 0) { Warn 'Couldn''t fetch it now; Kindred will try again the first time it starts.' }
        else { Ok 'Speech recognition ready' }
    }

    # --- 8. Shortcuts --------------------------------------------------------------------------
    $launcher = Join-Path $App 'Start Kindred.bat'
    $icon = Join-Path $App 'assets\kindred.ico'
    if (-not $NoShortcuts) {
        Step 'Shortcuts'
        $desktop = [Environment]::GetFolderPath('Desktop')
        $menu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Kindred'
        New-Item -ItemType Directory $menu -Force | Out-Null
        New-Shortcut (Join-Path $desktop 'Kindred.lnk') $launcher $App $icon
        New-Shortcut (Join-Path $menu 'Kindred.lnk') $launcher $App $icon
        $unin = Join-Path $App 'Uninstall Kindred.bat'
        if (Test-Path $unin) {
            $sh = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $menu 'Uninstall Kindred.lnk'))
            $sh.TargetPath = $unin; $sh.WorkingDirectory = $App; $sh.Save()
        }
        Ok 'Kindred is on your desktop and in the Start menu'
    }

    # --- Done ----------------------------------------------------------------------------------
    Write-Host ''
    Say 'Kindred is installed.' Green
    Info 'Start it from the Kindred icon on your desktop. The first start takes a minute while'
    Info 'the model loads. Use headphones if you can, so it doesn''t hear itself.'
    Write-Host ''
    if (-not $NoLaunch -and (Ask 'Start Kindred now?')) { Start-Process -FilePath $launcher -WorkingDirectory $App }
    $global:LASTEXITCODE = 0
}
catch {
    Write-Host ''
    Write-Host "Kindred wasn't fully installed:" -ForegroundColor Red
    Write-Host "  $($_.Exception.Message)" -ForegroundColor Red
    Write-Host ''
    Write-Host 'You can run the installer again at any time; it picks up where it stopped.' -ForegroundColor Gray
    Write-Host 'If you get stuck, open an issue at https://github.com/MrSharpBones/kindred/issues' -ForegroundColor Gray
    $global:LASTEXITCODE = 1
    # Run as a file (e.g. from "Install Kindred.bat"), report the failure in the exit code.
    # Never exit when pasted into someone's PowerShell: that would close their window.
    if ($PSCommandPath) { exit 1 }
}
}
