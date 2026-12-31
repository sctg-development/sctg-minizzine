#!/bin/sh
# Makes the board from the schematic: places the parts, draws the fast and the power tracks, lets a router do the slow signals, then checks everything.
#
#   sh route_board.sh [folder of the reports]        about two minutes
#
# The result, ../kicad/minizzine.kicad_pcb, is only written when KiCad finds no fault and no missing connection.  Never change it by hand: the next run
# would lose the change.  Change gen_board.py.
#
# Needs KiCad 10 and KiCadRoutingTools (https://github.com/drandyhaas/KiCadRoutingTools).  Variables: KICAD_APP, ROUTER, ROUTER_PYTHON.
set -e
cd "$(dirname "$0")"
HERE="$PWD"
OUT="$(mkdir -p "${1:-../../build/board}" && cd "${1:-../../build/board}" && pwd)"
APP="${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}"
PY="$APP/Frameworks/Python.framework/Versions/Current/bin/python3"
CLI="$APP/MacOS/kicad-cli"
ROUTER="${ROUTER:-$HERE/../../../KiCadRoutingTools/py_router}"
ROUTER_PYTHON="${ROUTER_PYTHON:-/opt/anaconda3/envs/KiCadRoutingTools/bin/python}"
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
# --same-net-pad-clearance: no via in a pad, where the solder would flow away; finish_board.py checks it.
# A fixed seed: the router goes through sets, whose order changes at each start of Python.
PYTHONHASHSEED=0 "$ROUTER_PYTHON" -X utf8 "$ROUTER/route.py" "$W/placed.kicad_pcb" "$W/routed.kicad_pcb" --nets "*" "!GND" "!+5V" --track-width 0.2 \
  --power-nets "+3V3" "/VBUS_K" "/VBUS_S" --power-nets-widths 0.5 0.6 0.6 --max-ripup 5 --net-priority /WL_nDIS:9 /BT_nDIS:8 \
  --clearance 0.16 --via-size 0.6 --via-drill 0.3 --board-edge-clearance 0.4 --hole-to-hole-clearance 0.25 --same-net-pad-clearance 0.1 \
  --keep-input-copper --no-fix-drc-settings --escalation board --fab-tier standard --layers F.Cu B.Cu > "$OUT/router.txt" 2>&1 ||
  { tail -20 "$OUT/router.txt"; exit 1; }
# The router changes the project beside its result: the rules of the schematic must win.
cp ../kicad/minizzine.kicad_pro "$W/routed.kicad_pro"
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
