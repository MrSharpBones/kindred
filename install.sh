#!/usr/bin/env bash
#
# Kindred installer for macOS and Linux.
#
# Two ways to run it:
#   1. Paste this into a terminal. It downloads Kindred, to ~/Library/Application Support/Kindred
#      on a Mac or ~/.local/share/kindred on Linux:
#        curl -fsSL https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.sh | bash
#   2. In a downloaded copy of Kindred:  bash install.sh
#
# What it does (each step is skipped if it's already done, so it's safe to run again):
#   - checks your computer (system, memory, graphics, disk space)
#   - installs uv, a small tool that gives Kindred its own private copy of Python 3.12
#   - creates a private Python environment (.venv) and installs Kindred's packages into it
#   - installs LM Studio's background service (llmster), if you don't have LM Studio
#   - downloads the AI model (about 6 GB) and the speech-recognition model (about 0.5 GB)
#   - adds Kindred to your Applications folder (Mac) or your apps menu (Linux)
#
# It doesn't need an administrator password, except on Linux if one system library
# (libatomic) is missing; it asks before installing that.
#
# Options (with the one-liner, put them after "bash -s --", e.g. ... | bash -s -- --dry-run):
#   --yes            don't ask before starting
#   --dry-run        only check and report what would be done; change nothing
#   --skip-models    don't download the AI or speech models now
#   --skip-lmstudio  don't install or set up LM Studio (if you run it elsewhere)
#   --no-shortcuts   don't add Kindred to Applications or the apps menu
#   --no-launch      don't offer to start Kindred at the end
#
# The one-liner installs the latest release (kindred.tar.gz from the project's Releases page).
#
# Environment: KINDRED_HOME (where the one-liner installs), KINDRED_SOURCE_URL (the .tar.gz
# to download Kindred from, instead of the latest release).

set -euo pipefail

RELEASE_URL="https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.tar.gz"
MAIN_URL="https://github.com/MrSharpBones/kindred/archive/refs/heads/main.tar.gz"   # if there's no release yet
SOURCE_URL="${KINDRED_SOURCE_URL:-$RELEASE_URL}"
PY_VERSION="3.12"
NEED_GB=10

YES=0; DRY=0; SKIP_MODELS=0; SKIP_LMS=0; NO_SHORTCUTS=0; NO_LAUNCH=0

if [ -t 1 ]; then
    C_CYAN=$'\033[36m'; C_GREEN=$'\033[32m'; C_YELLOW=$'\033[33m'; C_RED=$'\033[31m'
    C_DIM=$'\033[90m'; C_BOLD=$'\033[1m'; C_OFF=$'\033[0m'
else
    C_CYAN=; C_GREEN=; C_YELLOW=; C_RED=; C_DIM=; C_BOLD=; C_OFF=
fi

step() { printf '\n%s== %s%s\n' "$C_CYAN" "$1" "$C_OFF"; }
ok()   { printf '%s   OK  %s%s\n' "$C_GREEN" "$1" "$C_OFF"; }
warn() { printf '%s   !   %s%s\n' "$C_YELLOW" "$1" "$C_OFF"; }
info() { printf '       %s\n' "$1"; }
fail() {
    printf '\n%sKindred wasn'"'"'t fully installed:%s\n  %s\n\n' "$C_RED" "$C_OFF" "$1" >&2
    printf 'You can run the installer again at any time; it picks up where it stopped.\n' >&2
    printf 'If you get stuck, open an issue at https://github.com/MrSharpBones/kindred/issues\n' >&2
    exit 1
}

# Ask a yes/no question. When piped from curl, stdin is the script, so read from the terminal.
ask() {  # ask "question" default(y|n)
    local q="$1" def="${2:-y}" hint ans
    [ "$YES" = 1 ] && return 0
    if [ "$def" = y ]; then hint='[Y/n]'; else hint='[y/N]'; fi
    if [ -r /dev/tty ]; then
        printf '%s %s ' "$q" "$hint" > /dev/tty
        read -r ans < /dev/tty || ans=
    else
        ans=
    fi
    [ -z "$ans" ] && ans="$def"
    case "$ans" in [Yy]*) return 0 ;; *) return 1 ;; esac
}

have() { command -v "$1" >/dev/null 2>&1; }

download() {  # download URL FILE
    if have curl; then curl -fsSL --retry 3 -o "$2" "$1"
    elif have wget; then wget -q -O "$2" "$1"
    else fail "Neither curl nor wget is installed. Install one of them, then run this again."
    fi
}

# --- Finding things -------------------------------------------------------------------------

lmstudio_home() {
    local p="$HOME/.lmstudio-home-pointer"
    if [ -s "$p" ]; then head -n1 "$p"; else printf '%s' "$HOME/.lmstudio"; fi
}

find_lms() {
    local c; c="$(lmstudio_home)/bin/lms"
    if [ -x "$c" ]; then printf '%s' "$c"; return 0; fi
    if have lms; then command -v lms; return 0; fi
    return 1
}

find_lmstudio_app() {
    local p
    for p in "/Applications/LM Studio.app" "$HOME/Applications/LM Studio.app"; do
        [ -d "$p" ] && { printf '%s' "$p"; return 0; }
    done
    return 1
}

find_uv() {
    if have uv; then command -v uv; return 0; fi
    local p
    for p in "$HOME/.local/bin/uv" "$HOME/.cargo/bin/uv" "${XDG_BIN_HOME:-/nonexistent}/uv"; do
        [ -x "$p" ] && { printf '%s' "$p"; return 0; }
    done
    return 1
}

has_libatomic() {
    local l
    for l in ldconfig /sbin/ldconfig /usr/sbin/ldconfig; do
        if have "$l" || [ -x "$l" ]; then
            "$l" -p 2>/dev/null | grep -q 'libatomic\.so\.1' && return 0
        fi
    done
    ls /usr/lib*/libatomic.so.1 /usr/lib*/*/libatomic.so.1 /lib*/libatomic.so.1 \
       /lib*/*/libatomic.so.1 >/dev/null 2>&1
}

libatomic_command() {
    if have apt-get; then echo 'sudo apt-get install -y libatomic1'
    elif have dnf; then echo 'sudo dnf install -y libatomic'
    elif have yum; then echo 'sudo yum install -y libatomic'
    elif have pacman; then echo 'sudo pacman -S --needed --noconfirm gcc-libs'
    elif have zypper; then echo 'sudo zypper install -y libatomic1'
    else echo ''
    fi
}

# Reads a setting from config.json (or the example) without needing Python yet.
setting() {  # setting KEY DEFAULT
    local f v=""
    for f in "$APP/config.json" "$APP/config.example.json"; do
        if [ -f "$f" ]; then
            v="$(grep -Eo "\"$1\"[[:space:]]*:[[:space:]]*\"[^\"]+\"" "$f" | head -n1 | sed -E 's/.*:[[:space:]]*"([^"]+)"/\1/')" || v=""
            [ -n "$v" ] && { printf '%s' "$v"; return; }
        fi
    done
    printf '%s' "$2"
}

model_downloaded() {  # model_downloaded LMS MODEL
    "$1" ls --json 2>/dev/null | grep -Eq "\"modelKey\"[[:space:]]*:[[:space:]]*\"$2\""
}

free_gb() {  # free_gb DIR
    df -Pk "$1" 2>/dev/null | awk 'NR==2 { printf "%d", $4 / 1048576 }'
}

# --- Main -----------------------------------------------------------------------------------

main() {
    while [ $# -gt 0 ]; do
        case "$1" in
            -y|--yes) YES=1 ;;
            --dry-run) DRY=1 ;;
            --skip-models) SKIP_MODELS=1 ;;
            --skip-lmstudio) SKIP_LMS=1 ;;
            --no-shortcuts) NO_SHORTCUTS=1 ;;
            --no-launch) NO_LAUNCH=1 ;;
            -h|--help) sed -n '2,32p' "${BASH_SOURCE[0]:-/dev/null}" 2>/dev/null | sed 's/^# \{0,1\}//'; exit 0 ;;
            *) fail "Unknown option: $1 (try --help)" ;;
        esac
        shift
    done

    printf '\n  %sKindred installer%s\n' "$C_BOLD" "$C_OFF"
    printf '  %sPractise a language by talking to people who remember you.%s\n' "$C_DIM" "$C_OFF"
    [ "$DRY" = 1 ] && printf '  %sDry run: nothing will be changed.%s\n' "$C_YELLOW" "$C_OFF"

    # --- 1. Where is Kindred? ---------------------------------------------------------------
    local os arch here="" from_web=1
    os="$(uname -s)"; arch="$(uname -m)"
    if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
        here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
        [ -f "$here/server.py" ] && from_web=0
    fi
    if [ "$from_web" = 0 ]; then
        APP="$here"
    elif [ -n "${KINDRED_HOME:-}" ]; then
        APP="$KINDRED_HOME"
    elif [ "$os" = Darwin ]; then
        APP="$HOME/Library/Application Support/Kindred"
    else
        APP="${XDG_DATA_HOME:-$HOME/.local/share}/kindred"
    fi

    # --- 2. Check the computer --------------------------------------------------------------
    step 'Checking your computer'
    local mem_mb=0 apple_silicon=0
    case "$os" in
        Darwin)
            local mac_ver; mac_ver="$(sw_vers -productVersion 2>/dev/null || echo '?')"
            mem_mb=$(( $(sysctl -n hw.memsize) / 1048576 ))
            if [ "$arch" = arm64 ] || [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then
                apple_silicon=1
                ok "macOS $mac_ver on Apple Silicon"
            else
                ok "macOS $mac_ver on Intel"
                warn 'Intel Macs work, but the AI model runs slowly on them: each reply may take 10-30 seconds.'
            fi
            ;;
        Linux)
            local distro="Linux"
            [ -r /etc/os-release ] && distro="$(. /etc/os-release && printf '%s' "${PRETTY_NAME:-Linux}")"
            case "$arch" in
                x86_64|amd64|aarch64|arm64) ok "$distro ($arch)" ;;
                *) fail "Kindred needs a 64-bit Intel/AMD or ARM computer; this one is $arch." ;;
            esac
            # MemTotal leaves out memory the system reserves, so 16 GB shows as about 15.5.
            mem_mb=$(( $(awk '/^MemTotal:/ { print $2 }' /proc/meminfo) / 1024 ))
            ;;
        *) fail "This installer is for macOS and Linux. On Windows, use install.ps1 (see INSTALL.md)." ;;
    esac

    # Round to whole GB, and allow for the memory the system keeps for itself.
    local mem_gb=$(( (mem_mb + 512) / 1024 )) mem_ok=0 mem_good=0
    [ "$mem_mb" -ge 7400 ] && mem_ok=1
    [ "$mem_mb" -ge 15000 ] && mem_good=1
    if [ "$apple_silicon" = 1 ]; then
        # Apple Silicon shares memory between the processor and the graphics.
        if [ "$mem_good" = 1 ]; then ok "$mem_gb GB of memory, shared with the graphics"
        elif [ "$mem_ok" = 1 ]; then warn "$mem_gb GB of memory. That's enough, but close other big apps while you talk."
        else warn "$mem_gb GB of memory. That's less than the 8 GB Kindred needs; it may be very slow."
        fi
    else
        if [ "$mem_good" = 1 ]; then ok "$mem_gb GB of memory"
        elif [ "$mem_ok" = 1 ]; then warn "$mem_gb GB of memory. That's enough, but close other big programs while you talk."
        else warn "$mem_gb GB of memory. That's less than the 8 GB Kindred needs; it may be very slow."
        fi
    fi

    if [ "$os" = Linux ]; then
        local vram_mb=0 gpu_name=""
        if have nvidia-smi; then
            local line; line="$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits 2>/dev/null | head -n1 || true)"
            if [ -n "$line" ]; then gpu_name="${line%,*}"; vram_mb="${line##*, }"; vram_mb="${vram_mb%%.*}"; fi
        fi
        if [ "$vram_mb" = 0 ]; then
            local f b
            for f in /sys/class/drm/card*/device/mem_info_vram_total; do
                [ -r "$f" ] || continue
                b="$(cat "$f")"; b=$(( b / 1048576 ))
                if [ "$b" -gt "$vram_mb" ]; then vram_mb=$b; gpu_name="AMD graphics"; fi
            done
        fi
        local vram_gb=$(( (vram_mb + 512) / 1024 ))
        if [ "$vram_gb" -ge 6 ]; then ok "$gpu_name, $vram_gb GB of video memory"
        elif [ "$vram_gb" -ge 4 ]; then warn "$gpu_name, $vram_gb GB of video memory. Kindred will work, but replies will be slower."
        else warn 'No graphics card with enough memory was found. Kindred will run on the processor, so each reply may take 10-30 seconds.'
        fi
    fi

    local probe="$APP"; [ -d "$probe" ] || probe="$HOME"
    local free; free="$(free_gb "$probe")"; free="${free:-0}"
    if [ "$free" -lt "$NEED_GB" ]; then
        warn "Only $free GB free. Kindred needs about $NEED_GB GB (mostly the AI model)."
        ask 'Carry on anyway?' n || fail 'Stopped. Free up some space and run this again.'
    else
        ok "$free GB of free disk space"
    fi

    local uv="" lms="" lmapp="" need_atomic=0
    uv="$(find_uv || true)"
    lms="$(find_lms || true)"
    [ "$os" = Darwin ] && lmapp="$(find_lmstudio_app || true)"
    if [ "$os" = Linux ] && [ "$SKIP_LMS" = 0 ] && [ -z "$lms" ] && ! has_libatomic; then need_atomic=1; fi

    # The model name is the first "model" in the config (the "lmstudio" section comes first).
    # Whisper's size is read with Python once it's installed.
    local model="google/gemma-4-e4b" whisper="small" have_model=0
    [ -d "$APP" ] && model="$(setting model "$model")"
    if [ -n "$lms" ] && model_downloaded "$lms" "$model"; then have_model=1; fi

    # --- 3. Show the plan and ask once ------------------------------------------------------
    step 'Plan'
    if [ "$from_web" = 1 ]; then info "Download Kindred into $APP"; else info "Install Kindred in $APP"; fi
    if [ -n "$uv" ]; then info 'Use uv (already installed) for a private copy of Python 3.12'
    else info 'Install uv from astral.sh, a small tool that gives Kindred a private copy of Python 3.12'
    fi
    info "Create a private Python environment and install Kindred's packages (~1.5 GB)"
    if [ "$SKIP_LMS" = 1 ]; then info 'Leave LM Studio alone (--skip-lmstudio)'
    elif [ -n "$lms" ]; then info 'Use LM Studio (already installed)'
    elif [ -n "$lmapp" ]; then info 'Open LM Studio once so it sets up its command-line tool'
    else info "Install LM Studio's background service (llmster) from lmstudio.ai"
    fi
    if [ "$need_atomic" = 1 ]; then
        info "Install the system library libatomic, which LM Studio needs: $(libatomic_command) (asks for your password)"
    fi
    if [ "$SKIP_MODELS" = 0 ] && [ "$SKIP_LMS" = 0 ]; then
        if [ "$have_model" = 1 ]; then info "Use the AI model $model (already downloaded)"
        else info "Download the AI model $model (~6 GB)"
        fi
    fi
    [ "$SKIP_MODELS" = 0 ] && info "Download the speech model (~0.5 GB) if it isn't already there"
    if [ "$NO_SHORTCUTS" = 0 ]; then
        if [ "$os" = Darwin ]; then info 'Add Kindred to your Applications folder'
        else info 'Add Kindred to your apps menu'
        fi
    fi
    if [ "$DRY" = 1 ]; then printf '\n%sDry run finished. Nothing was changed.%s\n' "$C_YELLOW" "$C_OFF"; return 0; fi
    echo
    ask 'Go ahead?' y || { info 'Nothing was changed.'; return 0; }

    # --- 4. Get Kindred's files -------------------------------------------------------------
    if [ "$from_web" = 1 ]; then
        step 'Downloading Kindred'
        local tmp; tmp="$(mktemp -d)"
        if ! download "$SOURCE_URL" "$tmp/kindred.tar.gz"; then
            # Before the first release is published, the latest-release link doesn't exist yet.
            if [ "$SOURCE_URL" = "$RELEASE_URL" ] && have curl                && [ "$(curl -sL -o /dev/null -w '%{http_code}' "$RELEASE_URL")" = 404 ]; then
                info 'No release has been published yet, so this installs the latest code instead.'
                SOURCE_URL="$MAIN_URL"
                download "$SOURCE_URL" "$tmp/kindred.tar.gz" || { rm -rf "$tmp"; fail "Couldn't download Kindred from $SOURCE_URL. Check your internet connection."; }
            else
                rm -rf "$tmp"; fail "Couldn't download Kindred from $SOURCE_URL. Check your internet connection."
            fi
        fi
        tar -xzf "$tmp/kindred.tar.gz" -C "$tmp"
        local src; src="$(find "$tmp" -mindepth 1 -maxdepth 1 -type d | head -n1)"
        mkdir -p "$APP"
        # Copy over any earlier version. Your memories, sessions and config.json aren't in the
        # download, so they're left alone.
        cp -R "$src/." "$APP/"
        rm -rf "$tmp"
        ok "Kindred is in $APP"
    fi
    [ -f "$APP/VERSION" ] && ok "Kindred version $(head -n1 "$APP/VERSION" | tr -d '[:space:]')"
    chmod +x "$APP/install.sh" "$APP/uninstall.sh" "$APP/start-kindred.sh" 2>/dev/null || true
    if [ -f "$APP/config.json" ]; then
        # Now that Kindred's files are here, re-read the settings properly.
        model="$(setting model "$model")"
    fi

    # --- 5. Python, through uv --------------------------------------------------------------
    step 'Python'
    if [ -z "$uv" ]; then
        info 'Installing uv...'
        local tmp; tmp="$(mktemp -d)"
        download https://astral.sh/uv/install.sh "$tmp/uv-install.sh" || fail "Couldn't download uv. Check your internet connection."
        # UV_NO_MODIFY_PATH: Kindred calls uv by its full path, so your shell settings are left alone.
        UV_NO_MODIFY_PATH=1 sh "$tmp/uv-install.sh" >/dev/null || fail "Installing uv failed."
        rm -rf "$tmp"
        uv="$(find_uv || true)"
        [ -n "$uv" ] || fail "uv was installed but can't be found. Open a new terminal and run this again."
    fi
    ok "uv: $uv"

    local venv_py="$APP/.venv/bin/python"
    if [ ! -x "$venv_py" ] || ! "$venv_py" -c 'import sys; sys.exit(0 if (3, 11) <= sys.version_info[:2] < (3, 14) else 1)' 2>/dev/null; then
        info "Creating the private environment (.venv) with Python $PY_VERSION..."
        rm -rf "$APP/.venv"
        "$uv" venv --quiet --python "$PY_VERSION" "$APP/.venv" || fail "Couldn't create the Python environment."
    fi
    ok "Python $("$venv_py" -c 'import platform; print(platform.python_version())')"
    info "Installing Kindred's packages. The first time this takes a few minutes..."
    "$uv" pip install --quiet --python "$venv_py" -r "$APP/requirements.txt" \
        || fail 'Installing the packages failed. Check your internet connection and run this again.'
    ok 'Packages installed'
    whisper="$("$venv_py" - "$APP" <<'PY'
import json, sys
from pathlib import Path
app = Path(sys.argv[1]); size = "small"
for name in ("config.example.json", "config.json"):
    try:
        size = json.loads((app / name).read_text(encoding="utf-8")).get("whisper", {}).get("model", size)
    except Exception:
        pass
print(size)
PY
)"

    # --- 6. LM Studio -----------------------------------------------------------------------
    if [ "$SKIP_LMS" = 0 ]; then
        step 'LM Studio'
        if [ -z "$lms" ]; then
            if [ -n "$lmapp" ]; then
                info 'Opening LM Studio once so it can finish setting up. You can skip its welcome screens.'
                open -a "$lmapp" || true

                for _ in $(seq 1 90); do lms="$(find_lms || true)"; [ -n "$lms" ] && break; sleep 2; done
            else
                if [ "$need_atomic" = 1 ]; then
                    local cmd; cmd="$(libatomic_command)"
                    [ -n "$cmd" ] || fail "LM Studio needs the system library libatomic.so.1. Install it with your package manager, then run this again."
                    info "LM Studio needs the system library libatomic. Installing it with: $cmd"
                    if ask 'Run that now? It asks for your password.' y; then
                        eval "$cmd" < /dev/null || fail "Installing libatomic failed. Run '$cmd' yourself, then run this again."
                    else
                        fail "Run '$cmd' yourself, then run this again."
                    fi
                fi
                info "Installing llmster, LM Studio's background service..."
                local tmp; tmp="$(mktemp -d)"
                download https://lmstudio.ai/install.sh "$tmp/llmster-install.sh" || fail "Couldn't download LM Studio. Check your internet connection."
                # LMS_NO_MODIFY_PATH: Kindred finds 'lms' by itself, so your shell settings are left alone.
                LMS_NO_MODIFY_PATH=1 sh "$tmp/llmster-install.sh" || { rm -rf "$tmp"; fail "Installing LM Studio's background service failed."; }
                rm -rf "$tmp"
                lms="$(find_lms || true)"
            fi
            [ -n "$lms" ] || fail "LM Studio is installed, but its 'lms' tool isn't set up yet. Open LM Studio once (Settings > Developer > install the lms CLI), then run this again."
        fi
        ok "LM Studio's command-line tool: $lms"

        if [ "$SKIP_MODELS" = 0 ]; then
            if model_downloaded "$lms" "$model"; then
                ok "The AI model $model is already downloaded"
            else
                info "Downloading the AI model $model (~6 GB). This is the long part..."
                "$lms" get "$model" -y || fail "The model download didn't finish. Run this again to resume, or download '$model' in LM Studio."
                ok 'AI model downloaded'
            fi
        fi
    fi

    # --- 7. Speech recognition --------------------------------------------------------------
    if [ "$SKIP_MODELS" = 0 ]; then
        step 'Speech recognition'
        info "Fetching the Whisper '$whisper' model (skipped if you already have it)..."
        if "$venv_py" -c "from faster_whisper import WhisperModel; WhisperModel('$whisper', device='cpu', compute_type='int8')"; then
            ok 'Speech recognition ready'
        else
            warn "Couldn't fetch it now; Kindred will try again the first time it starts."
        fi
    fi

    # --- 8. Shortcuts -----------------------------------------------------------------------
    if [ "$NO_SHORTCUTS" = 0 ]; then
        step 'Shortcuts'
        if [ "$os" = Darwin ]; then make_mac_app; ok 'Kindred is in your Applications folder (~/Applications)'
        else make_linux_entry; ok 'Kindred is in your apps menu'
        fi
    fi

    # --- Done -------------------------------------------------------------------------------
    printf '\n%sKindred is installed.%s\n' "$C_GREEN" "$C_OFF"
    if [ "$NO_SHORTCUTS" = 0 ]; then
        if [ "$os" = Darwin ]; then info 'Start it from Kindred in your Applications folder or Launchpad.'
        else info 'Start it from Kindred in your apps menu.'
        fi
    fi
    info "Or run: \"$APP/start-kindred.sh\""
    info "The first start takes a minute while the model loads. Use headphones if you can."
    echo
    if [ "$NO_LAUNCH" = 0 ] && [ "$YES" = 0 ] && ask 'Start Kindred now?' y; then
        exec "$APP/start-kindred.sh"
    fi
}

make_mac_app() {
    local bundle="$HOME/Applications/Kindred.app"
    rm -rf "$bundle"
    mkdir -p "$bundle/Contents/MacOS" "$bundle/Contents/Resources"
    # The app opens Terminal running Kindred, so you can see it working and close it when done.
    cat > "$bundle/Contents/MacOS/Kindred" <<EOF
#!/bin/bash
exec open -a Terminal "$APP/.kindred.command"
EOF
    chmod +x "$bundle/Contents/MacOS/Kindred"
    cat > "$APP/.kindred.command" <<EOF
#!/bin/bash
exec "$APP/start-kindred.sh"
EOF
    chmod +x "$APP/.kindred.command"
    cat > "$bundle/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>Kindred</string>
    <key>CFBundleDisplayName</key><string>Kindred</string>
    <key>CFBundleIdentifier</key><string>io.github.mrsharpbones.kindred</string>
    <key>CFBundleExecutable</key><string>Kindred</string>
    <key>CFBundleIconFile</key><string>kindred</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleVersion</key><string>1.0</string>
    <key>LSMinimumSystemVersion</key><string>11.0</string>
</dict>
</plist>
EOF
    # Turn the PNG icon into a macOS icon with the tools that come with macOS.
    if have sips && have iconutil && [ -f "$APP/assets/kindred.png" ]; then
        local set; set="$(mktemp -d)/kindred.iconset"; mkdir -p "$set"
        local s
        for s in 16 32 128 256 512; do
            sips -z "$s" "$s" "$APP/assets/kindred.png" --out "$set/icon_${s}x${s}.png" >/dev/null 2>&1 || true
            sips -z $((s * 2)) $((s * 2)) "$APP/assets/kindred.png" --out "$set/icon_${s}x${s}@2x.png" >/dev/null 2>&1 || true
        done
        iconutil -c icns "$set" -o "$bundle/Contents/Resources/kindred.icns" 2>/dev/null || true
        rm -rf "$(dirname "$set")"
    fi
    touch "$bundle"   # makes Finder pick up the icon
}

make_linux_entry() {
    local dir="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
    mkdir -p "$dir"
    cat > "$dir/kindred.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Kindred
Comment=Practise a language by talking to people who remember you
Exec="$APP/start-kindred.sh"
Icon=$APP/assets/kindred.png
Terminal=true
Categories=Education;Languages;
EOF
    chmod +x "$dir/kindred.desktop"
    have update-desktop-database && update-desktop-database "$dir" >/dev/null 2>&1 || true
}

# Everything is inside main, so a half-downloaded script never runs part of the install.
main "$@"
