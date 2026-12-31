#!/usr/bin/env sh
# MADE BY BOSS
# Works on Termux and Kali: sh run.sh [username] [--save]
cd "$(dirname "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then PY=python3
elif command -v python >/dev/null 2>&1; then PY=python
else
    echo "[!] Python not found. Termux: pkg install python | Kali: sudo apt install python3"
    exit 1
fi
exec "$PY" userfinder.py "$@"
