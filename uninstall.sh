#!/usr/bin/env bash
#
# Kindred uninstaller for macOS and Linux:  bash uninstall.sh
#
# It removes:
#   - Kindred in your Applications folder (Mac) or apps menu (Linux)
#   - Kindred's private Python environment (.venv)
# It asks before removing:
#   - your conversations, memories and settings (sessions/, memories/, logs/, config.json, companion/)
#   - the speech-recognition model it downloaded
#   - the Kindred folder itself, if the one-line installer created it
#
# It leaves LM Studio, the AI model and uv alone, because other programs may use them.
# The end of this script explains how to remove those too.
#
# Options: --yes  answer yes to every question (this deletes your conversations too)

set -euo pipefail
YES=0
[ "${1:-}" = "--yes" ] && YES=1

APP="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ok()   { printf '   OK  %s\n' "$1"; }
info() { printf '       %s\n' "$1"; }
ask() {
    [ "$YES" = 1 ] && return 0
    local ans=
    if [ -r /dev/tty ]; then printf '%s [y/N] ' "$1" > /dev/tty; read -r ans < /dev/tty || ans=; fi
    case "$ans" in [Yy]*) return 0 ;; *) return 1 ;; esac
}

printf '\n  Kindred uninstaller\n\n'
info "Kindred is in $APP"
echo
ask 'Remove Kindred from this computer?' || { info 'Nothing was changed.'; exit 0; }

# Kindred must not be running.
if command -v pgrep >/dev/null 2>&1; then
    pids="$(pgrep -f "$APP/.venv/bin/python" || true)"
    if [ -n "$pids" ]; then info 'Closing Kindred...'; kill $pids 2>/dev/null || true; sleep 1; fi
fi

# Shortcuts: only remove ones that point at this copy of Kindred.
mac_app="$HOME/Applications/Kindred.app"
if [ -f "$mac_app/Contents/MacOS/Kindred" ] && grep -qF "$APP/" "$mac_app/Contents/MacOS/Kindred"; then
    rm -rf "$mac_app"; ok 'Removed Kindred from your Applications folder'
fi
desktop="${XDG_DATA_HOME:-$HOME/.local/share}/applications/kindred.desktop"
if [ -f "$desktop" ] && grep -qF "$APP/" "$desktop"; then
    rm -f "$desktop"; ok 'Removed Kindred from your apps menu'
fi
rm -f "$APP/.kindred.command"

if [ -d "$APP/.venv" ]; then rm -rf "$APP/.venv"; ok 'Removed the Python environment'; fi
find "$APP" -type d -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true

mine=()
for x in sessions memories logs config.json companion; do [ -e "$APP/$x" ] && mine+=("$APP/$x"); done
if [ "${#mine[@]}" -gt 0 ]; then
    echo
    info 'Your conversations, what each person remembers about you, and your settings are still here.'
    if ask "Delete them too? This can't be undone."; then
        rm -rf "${mine[@]}"; ok 'Deleted your conversations, memories and settings'
    else
        info 'Kept them. Reinstalling Kindred in this folder picks them up again.'
    fi
fi

hf="${HF_HOME:-$HOME/.cache/huggingface}/hub"
whisper=()
for d in "$hf"/models--Systran--faster-whisper-*; do [ -d "$d" ] && whisper+=("$d"); done
if [ "${#whisper[@]}" -gt 0 ]; then
    echo
    if ask 'Delete the speech-recognition model (about 0.5 GB)? Other apps that use Whisper would download it again.'; then
        rm -rf "${whisper[@]}"; ok 'Deleted the speech-recognition model'
    fi
fi

for web in "$HOME/Library/Application Support/Kindred" "${XDG_DATA_HOME:-$HOME/.local/share}/kindred"; do
    if [ "$APP" = "$web" ] && [ ! -e "$APP/sessions" ] && [ ! -e "$APP/memories" ]; then
        echo
        if ask "Delete the Kindred folder itself ($APP)?"; then
            cd "$HOME"; rm -rf "$APP"; ok 'Deleted the Kindred folder'
        fi
    fi
done

printf '\nKindred has been removed.\n\n'
info 'Left in place, in case other programs use them:'
info "  - The AI model: run  ~/.lmstudio/bin/lms ls  to see it, and delete it in LM Studio's"
info '    My Models, or remove its folder under ~/.lmstudio/models (about 6 GB).'
info "  - LM Studio: drag the app to the Bin (Mac), or, for the background service,"
info '    run  ~/.lmstudio/bin/lms daemon down  and delete ~/.lmstudio.'
info '  - uv and its Python:  uv cache clean; rm -r "$(uv python dir)"; rm ~/.local/bin/uv ~/.local/bin/uvx'
