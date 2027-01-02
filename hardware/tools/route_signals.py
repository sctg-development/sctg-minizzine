# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Routes the slow signals: the last copper of the board, after the fast and the power tracks of gen_board.py.

    python3 route_signals.py <placed.kicad_pcb> <working folder> <routed.kicad_pcb>

Only what belongs to this board is here.  The library sctg-eda starts the router, judges its result with KiCad and repairs what stays open.
Exit status 1 when a connection is missing.
"""
import os
import shutil
import sys

from sctg_eda.route import Routing

# Usual places on the computer of the author.  The router is beside this repository, where `Routing` finds it alone.
os.environ.setdefault("KRT_PY", "/opt/anaconda3/envs/KiCadRoutingTools/bin/python")


def main(placed, work, routed):
    """Route, then copy the result to ``routed``.  Returns the exit status."""
    # The ground and the 5 V are areas.  0.4 mm to the edge: a little more than the 0.3 mm of the rule.
    job = Routing(work, placed, areas=["GND", "+5V"], edge=0.4)
    # One stage is enough here.  These two signals of the module go first, as in the first routing of this
    # board: another order gives another board.
    job.stage("signals", ["*", "!GND", "!+5V"], widths={"+3V3": 0.5, "/VBUS_K": 0.6, "/VBUS_S": 0.6}, first={"/WL_nDIS": 9, "/BT_nDIS": 8}, ripup=5)
    job.repair()
    shutil.copyfile(job.board, routed)
    return 1 if job.open or job.faults else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
