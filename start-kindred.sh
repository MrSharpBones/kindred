#!/usr/bin/env bash
# Starts Kindred on macOS or Linux: LM Studio's server and model, speech recognition, then the
# app window. Keep this terminal open while you talk; closing it closes Kindred.
cd "$(dirname "$0")" || exit 1
printf '\033]0;Kindred\007'
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=python3; fi
if ! "$PY" server.py; then
    echo
    echo "Kindred stopped with an error. If it's your first time, run install.sh (see INSTALL.md)."
    read -r -p "Press Enter to close. " _ || true
fi
