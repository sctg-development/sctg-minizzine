# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Parts list and places of the parts, with the columns that JLCPCB expects, and archive of the layers.

    <python of KiCad> jlcpcb_files.py <places of KiCad.csv> <board.kicad_pcb> <folder>
    python3 jlcpcb_files.py --archive <folder of the layers> <file.zip>

Both lists come from the same design, so a part cannot be in one and not in the other: JLCPCB would leave its place empty.
"""
import csv
import pathlib
import re
import sys
import zipfile

from design import PARTS

# Degrees added to the angle of KiCad, by LCSC code: the drawing of a part in the catalogue of JLCPCB does not always start from the same position.
# Found on 2026-12-31 in their preview, by comparing pin 1 or the pegs with the board.  A new part needs the same look: see the README.
TURNS = {
    "C55136": 270,                                       # SY6280AAC, SOT-23-5: their pins 1 to 3 are below, those of KiCad on the left
    "C7519": 270,                                        # USBLC6-2SC6, SOT-23-6: the same
    "C54408": 180,                                       # RJ45: the pegs were 3.8 mm away from their holes
    "C42372528": 90,                                     # header of 40 pins: it stood across the board
}


def middles(board):
    """``{reference: (x, y)}`` of the middle of the pads, in mm, y upwards as in the file of KiCad.

    KiCad gives the origin of the footprint, which is pin 1 for a connector with through holes: J3 would be soldered 24 mm away from its place.
    """
    import pcbnew                                        # here and not above: ``archive`` works with any Python
    result = {}
    for footprint in pcbnew.LoadBoard(str(board)).GetFootprints():
        # The pads and not the drawing: the legs are what must meet the board.
        box = pcbnew.BOX2I()
        for pad in footprint.Pads():
            box.Merge(pad.GetBoundingBox())
        if footprint.Pads():
            # KiCad counts in nanometres, with y downwards.
            result[footprint.GetReference()] = (box.GetCenter().x / 1e6, -box.GetCenter().y / 1e6)
    return result


def lists(places, board, folder):
    """Write ``bom.csv`` and ``cpl.csv`` in ``folder``.  Raises ``ValueError`` when a part to buy has no code or no place."""
    # Test points and solder jumpers are only copper, and "dnp" parts stay empty on purpose: nothing to buy.
    parts = {ref: one for ref, one in PARTS.items() if one["bom"] and not one["dnp"]}
    # Without a code, JLCPCB guesses from the value: a part that nobody has chosen would be soldered.
    missing = [ref for ref, one in parts.items() if not one["lcsc"]]
    # Only the side and the angle are read from this file: its positions are those of the origins, see middles().
    rows = {row["Ref"]: row for row in csv.DictReader(open(places, encoding="utf-8"))}
    if missing or set(parts) - set(rows):
        raise ValueError(f"without code: {missing}, without place: {sorted(set(parts) - set(rows))}")
    centres = middles(board)
    # One line for each code to buy, not for each value.
    groups = {}
    for ref, one in parts.items():
        groups.setdefault(one["lcsc"], []).append(ref)
    with open(folder / "bom.csv", "w", newline="", encoding="utf-8") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for code, refs in groups.items():
            one = parts[refs[0]]
            out.writerow([one["mpn"] or one["value"], ",".join(refs), one["footprint"].split(":")[1], code])
    with open(folder / "cpl.csv", "w", newline="", encoding="utf-8") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for ref, one in parts.items():
            row = rows[ref]
            angle = (float(row["Rot"]) + TURNS.get(one["lcsc"], 0)) % 360
            out.writerow([ref, f"{centres[ref][0]:.3f}mm", f"{centres[ref][1]:.3f}mm", row["Side"].capitalize(), f"{angle:g}"])
    print(f"parts list: {len(groups)} references, {len(parts)} parts")


def without_dates(name, data):
    """Content of a layer without the date that KiCad writes in it: what is left only changes with the board."""
    text = data.decode("utf-8")
    text = re.sub(r"\n[^\n]*(CreationDate|Created by KiCad|DRILL file|\"CreationDate\")[^\n]*", "", text)
    return name, text


def archive(folder, target):
    """Zip the layers in a fixed order, with a fixed date.  The file on disk stays as it is when the layers are the same."""
    layers = {p.name: p.read_bytes() for p in sorted(folder.iterdir()) if p.suffix == ".drl" or p.suffix.startswith(".g")}
    if target.exists():
        with zipfile.ZipFile(target) as old:
            # KiCad writes the date in each layer: a plain comparison would show a change at each run.
            if sorted(without_dates(n, old.read(n)) for n in old.namelist()) == sorted(without_dates(n, d) for n, d in layers.items()):
                print("archive: no change")
                return
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as new:
        for name, data in layers.items():
            new.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
    print(f"archive: {len(layers)} files")


if __name__ == "__main__":
    if sys.argv[1] == "--archive":
        archive(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
    else:
        lists(sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]))
