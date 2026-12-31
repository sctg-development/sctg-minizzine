#!/bin/sh
# Writes the files of the manufacturer in hardware/production: Gerber and drill archive, parts list, places of the parts.
#
#   sh make_production.sh
#
# Run it after route_board.sh and commit the result with the board: files older than the board would make another board.
set -e
cd "$(dirname "$0")/.."
APP="${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}"
CLI="$APP/MacOS/kicad-cli"
PY="$APP/Frameworks/Python.framework/Versions/Current/bin/python3"
BOARD=kicad/minizzine.kicad_pcb
D="$(mktemp -d)"
trap 'rm -r "$D"' EXIT
mkdir -p production
# All four copper layers are named: when an inner one is missing, the manufacturer makes the board without it and asks nothing.
LAYERS=F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts
"$CLI" pcb export gerbers --layers "$LAYERS" --subtract-soldermask --output "$D/" "$BOARD" > /dev/null 2>&1
# Two drill files: in a single one, the holes of the screws could be plated.
"$CLI" pcb export drill --excellon-separate-th --output "$D/" "$BOARD" > /dev/null 2>&1
COUNT="$(ls "$D" | grep -v gbrjob | grep -c '\.g')"
[ "$COUNT" = 11 ] || { echo "11 layers expected, $COUNT written"; exit 1; }
"$CLI" pcb export pos --format csv --units mm --side both --exclude-dnp --output "$D/places.csv" "$BOARD" > /dev/null 2>&1
"$PY" -B tools/jlcpcb_files.py "$D/places.csv" "$BOARD" production 2> /dev/null
# The date of the files changes at each export, and so does the archive: replace it only when a layer has really changed.
python3 -B tools/jlcpcb_files.py --archive "$D" production/minizzine-gerbers.zip
