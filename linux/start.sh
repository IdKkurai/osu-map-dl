#!/bin/sh
cd "$(dirname "$0")/.." && exec python3 osu_map_dl.py "$@"
