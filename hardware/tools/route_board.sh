#!/bin/sh
# Makes the board from the schematic: places the parts, draws the fast and the power tracks, lets a router do the slow signals, then checks everything.
#
#   sh route_board.sh [folder of the reports]        about four minutes
#
# The result, ../kicad/minizzine.kicad_pcb, is only written when KiCad finds no fault and no missing connection.  Never change it by hand: the next run
# would lose the change.  Change gen_board.py.
#
# Needs KiCad 10, KiCadRoutingTools (https://github.com/drandyhaas/KiCadRoutingTools) and the library of ../requirements.txt.  Variables: KICAD_APP for
# KiCad, KRT for the folder of the router and KRT_PY for its Python, when they are not in their usual places.
set -e
cd "$(dirname "$0")"
OUT="$(mkdir -p "${1:-../../build/board}" && cd "${1:-../../build/board}" && pwd)"
APP="${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}"
PY="$APP/Frameworks/Python.framework/Versions/Current/bin/python3"
CLI="$APP/MacOS/kicad-cli"
# KiCad on macOS prints a page of warnings about fonts at each start: they would hide a real message.
quiet() { "$@" 2> "$OUT/messages.txt" || { cat "$OUT/messages.txt"; exit 1; }; }

sh check_schematic.sh "$OUT"
W="$OUT/work"
rm -rf "$W"
mkdir "$W"
# Every step has its own board, and each board needs a project file of the same name: it holds the rules.
cp -R ../kicad/. "$W/"
rm -f "$W/minizzine.kicad_pcb"
for step in placed routed final; do cp ../kicad/minizzine.kicad_pro "$W/$step.kicad_pro"; done
cp ../kicad/minizzine.kicad_sch "$W/final.kicad_sch"
quiet "$PY" -B gen_board.py "$W/placed.kicad_pcb" "$OUT/minizzine.net"
# The slow signals: see route_signals.py for what belongs to this board.  Its working folder keeps a journal of what was tried.
python3 -B route_signals.py "$W/placed.kicad_pcb" "$W/route" "$W/routed.kicad_pcb"
quiet "$PY" -B finish_board.py "$W/routed.kicad_pcb" "$W/final.kicad_pcb"
quiet "$CLI" pcb drc --severity-all --schematic-parity --format json -o "$OUT/drc.json" "$W/final.kicad_pcb"
python3 - "$OUT/drc.json" <<'PYTHON'
import json, sys
report = json.load(open(sys.argv[1]))
found = [x for key in ("violations", "unconnected_items", "schematic_parity") for x in report[key]]
for x in found:
    print(x["type"], x["description"], [i["description"] for i in x["items"]])
print("DRC:", len(found) or "nothing to report")
sys.exit(bool(found))
PYTHON
cp "$W/final.kicad_pcb" ../kicad/minizzine.kicad_pcb
echo "board written: hardware/kicad/minizzine.kicad_pcb"
