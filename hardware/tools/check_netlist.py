# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Compares the net list that KiCad exports from the drawing with the circuit of ``design.py``.

    python3 check_netlist.py <file.net>

The drawing is made of points that must touch: a label half a step away from its pin looks connected and is not.  This check reads what KiCad
understood.  Exit status 1 on any difference.
"""
import sys

import design
from gen_schematic import parse


def exported(path):
    """``{frozenset of (reference, pin): name}`` of the nets of a file, without those that hold a single pin."""
    result = {}
    with open(path, encoding="utf-8") as file:
        tree = parse(file.read())
    for node in next(n for n in tree if n[0] == "nets")[1:]:
        fields = [f for f in node if isinstance(f, list)]
        pins = frozenset((next(p[1] for p in f if p[0] == "ref").strip('"'), next(p[1] for p in f if p[0] == "pin").strip('"'))
                         for f in fields if f[0] == "node")
        if len(pins) > 1:
            result[pins] = next(f[1] for f in fields if f[0] == "name").strip('"')
    return result


def main():
    """Print each net that differs and return the exit status."""
    found, wanted = exported(sys.argv[1]), {frozenset(pins): net for net, pins in design.nets().items()}
    faults = [f"missing or changed: {net}" for pins, net in wanted.items() if pins not in found]
    faults += [f"not wanted: {net} {sorted(pins)[:6]}" for pins, net in found.items() if pins not in wanted]
    faults += [f"name: {net} is called {found[pins]}" for pins, net in wanted.items() if pins in found and found[pins].lstrip("/") != net]
    print("\n".join(faults) or f"net list: {len(wanted)} nets, as in design.py")
    return bool(faults)


if __name__ == "__main__":
    sys.exit(main())
