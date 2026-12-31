#!/bin/sh
# Draws the schematic, then checks it: electrical rules of KiCad with every severity, and net list against design.py.
#
#   sh check_schematic.sh [folder of the reports]
#
# KICAD_CLI gives another installation of KiCad.  The exit status is 0 only when both checks find nothing.
set -eu
TOOLS="$(cd "$(dirname "$0")" && pwd)"
CLI="${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}"
OUT="${1:-$(mktemp -d)}"
SHEET="$TOOLS/../kicad/minizzine.kicad_sch"

python3 -B "$TOOLS/footprints.py" > /dev/null
python3 -B "$TOOLS/gen_schematic.py"
# The messages of the font library of some computers hide the real ones: they are kept in a file.
"$CLI" sch erc --severity-all --format json --exit-code-violations -o "$OUT/erc.json" "$SHEET" > "$OUT/erc.log" 2>&1 || {
  python3 -c "
import json, sys
for sheet in json.load(open(sys.argv[1]))['sheets']:
    for fault in sheet['violations']:
        print('ERC:', fault['type'], [item['description'] for item in fault['items']])" "$OUT/erc.json"
  exit 1
}
echo "ERC: nothing to report"
"$CLI" sch export netlist -o "$OUT/minizzine.net" "$SHEET" > "$OUT/netlist.log" 2>&1
python3 -B "$TOOLS/check_netlist.py" "$OUT/minizzine.net"
