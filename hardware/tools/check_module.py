# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Compares the contacts of the module with the carrier board published by Raspberry Pi: place of the 200 contacts, and signal of each one.

    <python of KiCad> check_module.py <CM5IO.kicad_pcb> <minizzine.kicad_pcb>

Why: our connectors come from a table typed for this project, and the module is under the board, so everything is mirrored.  A test written with the
same table would accept a module turned round.  The official board is a second source.  It is not in this repository: download "Compute Module 5 IO Board
design files" from https://pip.raspberrypi.com (their licence is not ours).

Exit code 1 when a contact is more than 0.01 mm away.  The pairs of names are printed for a person: the two boards do not use the same words.
"""
import re
import sys

import pcbnew

# Middle of the four screws of the module on each board, in mm.
OFFICIAL, OURS = (179.0, 97.5), (28.0, 28.5)


def contacts(board, reference, offset=0):
    """Contacts of one part: number -> (x, y, net)."""
    part = board.FindFootprintByReference(reference)
    return {int(p.GetNumber()) + offset: (p.GetPosition().x / 1e6, p.GetPosition().y / 1e6, p.GetNetname()) for p in part.Pads() if p.GetNumber().isdigit()}


def main():
    """Compare and print."""
    official = contacts(pcbnew.LoadBoard(sys.argv[1]), "Module1")
    board = pcbnew.LoadBoard(sys.argv[2])
    ours = {**contacts(board, "J1"), **contacts(board, "J2", 100)}
    # x and y exchanged: a quarter of a turn and a mirror, because our module hangs below the board.
    far = max(max(abs(ours[n][0] - OURS[0] - (y - OFFICIAL[1])), abs(ours[n][1] - OURS[1] - (x - OFFICIAL[0]))) for n, (x, y, _) in official.items())
    for n in sorted(official):
        name = re.sub(r"unconnected-\(J\d-(.*)-Pad\d+\)", r"(not used: \1)", ours[n][2].strip("/"))
        print(f"{n:4} {official[n][2].split('/')[-1]:45} {name}")
    print(f"{len(official)} contacts, largest distance {far:.3f} mm")
    return 1 if far > 0.01 or len(official) != 200 or len(ours) != 200 else 0


if __name__ == "__main__":
    sys.exit(main())
