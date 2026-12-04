#!/usr/bin/env sh
set -eu
if ! python3 -c "import pygame" 2>/dev/null; then
    echo "pygame not found, installing..."
    python3 -m pip install -r requirements.txt
fi
exec python3 aladdin.py
