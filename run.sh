#!/bin/sh
# Starts Summer Riichi. The first run sets up a private copy of pygame-ce.
cd "$(dirname "$0")" || exit 1
if ! .venv/bin/python -c "import pygame" 2>/dev/null; then
    echo "First run: setting up..."
    python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt || exit 1
    .venv/bin/pip install -q --only-binary=:all: moderngl    # for upscaling; not essential
fi
exec .venv/bin/python main.py
