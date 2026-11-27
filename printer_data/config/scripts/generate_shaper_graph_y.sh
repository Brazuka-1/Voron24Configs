#!/bin/bash

SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &>/dev/null && pwd)

NEWY=$(find /tmp -name "resonances_y_*.csv" -printf '%T@ %p\n' | sort -n | tail -1 | cut -f2- -d" ")
DATE=$(date +'%Y-%m-%d-%H%M%S')
if [ ! -d "$SCRIPT_DIR/../input_shaper" ]; then
    mkdir "$SCRIPT_DIR"/../input_shaper
    chown monolith24:monolith24 "$SCRIPT_DIR"/../input_shaper
fi

~/klippy-env/bin/python ~/klipper/scripts/calibrate_shaper.py "$NEWY" -o "$SCRIPT_DIR"/../input_shaper/resonances_y_"$DATE".png
