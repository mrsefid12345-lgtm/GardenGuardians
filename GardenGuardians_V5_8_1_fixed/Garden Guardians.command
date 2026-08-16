#!/bin/bash
# macOS: double-click this file to launch the game.
cd "$(dirname "$0")"
python3 -m pip show pygame >/dev/null 2>&1 || pip3 install -r requirements.txt
python3 main.py
