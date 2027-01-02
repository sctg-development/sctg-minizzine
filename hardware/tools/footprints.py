# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Footprints of the board that the KiCad libraries do not have, drawn from the drawings of the makers.

    python3 footprints.py

Each function returns the text of one ``.kicad_mod`` file.  Axes of KiCad: X to the right, Y down, seen from the side of the part.
"""
import os
import pathlib
import re

FOLDER = pathlib.Path(__file__).resolve().parent.parent / "kicad" / "minizzine.pretty"
# Libraries of KiCad.  KICAD10_FOOTPRINT_DIR replaces the place of macOS on the other systems.
KICAD = pathlib.Path(os.environ.get("KICAD10_FOOTPRINT_DIR", "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"))


def pad(number, kind, shape, x, y, width, height, drill=0.0):
    """One pad.  ``kind``: "smd", "thru_hole" or "np_thru_hole" (hole without copper)."""
    layers = '"F.Cu" "F.Mask" "F.Paste"' if kind == "smd" else '"*.Cu" "*.Mask"'
    hole = f" (drill {drill:g})" if drill else ""
    rounded = " (roundrect_rratio 0.2)" if shape == "roundrect" else ""
    return f'\t(pad "{number}" {kind} {shape} (at {x:g} {y:g}) (size {width:g} {height:g}){hole} (layers {layers}){rounded})'


def line(points, layer, width=0.12):
    """Open line through ``points``."""
    return "\n".join(f'\t(fp_line (start {a[0]:g} {a[1]:g}) (end {b[0]:g} {b[1]:g}) (stroke (width {width}) (type solid)) (layer "{layer}"))'
                     for a, b in zip(points, points[1:]))


def box(x0, y0, x1, y1, layer, width=0.12):
    """Closed rectangle."""
    return line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], layer, width)


def footprint(name, description, attribute, reference, value, *drawing):
    """Complete file.  ``attribute``: "smd" or "through_hole"; ``reference`` and ``value``: places of these texts."""
    font = "(effects (font (size 1 1) (thickness 0.15)))"
    return "\n".join([f'(footprint "{name}" (version 20260206) (generator "minizzine_footprints") (generator_version "1.0") (layer "F.Cu")',
                      f'\t(descr "{description}")',
                      f'\t(property "Reference" "REF**" (at {reference[0]:g} {reference[1]:g} 0) (layer "F.SilkS") {font})',
                      f'\t(property "Value" "{name}" (at {value[0]:g} {value[1]:g} 0) (layer "F.Fab") {font})',
                      f"\t(attr {attribute})", *drawing, ")", ""])


def battery_holder():
    """CR2032 holder: one footprint for three parts with the same body of 28.5 x 16 mm.

    | Part | Mounting | Contacts of the drawing |
    |---|---|---|
    | Q&J CR2032-BS-6-1 (LCSC C70377) | surface, by the assembler | pads from 13.0 to 16.0 mm |
    | Keystone 1060 | surface | pads from 13.35 to 15.95 mm |
    | Keystone 1059 | through holes, by hand | holes at 13.45 mm: one for "-", two 2.54 mm apart for "+" |

    The surface pads start at 14.5 mm, after the copper of the holes: with a common area, the solder paste would flow into the holes and the
    surface part would get a weak joint.  The tails of both surface parts lie from 14.25 to 15.65 mm at least: 1.15 mm of them stay soldered.
    """
    pads = [pad(1, "smd", "roundrect", 15.45, 0, 1.9, 4.2), pad(2, "smd", "roundrect", -15.45, 0, 1.9, 4.2),
            pad(1, "thru_hole", "circle", 13.45, 1.27, 1.5, 1.5, 0.97), pad(1, "thru_hole", "circle", 13.45, -1.27, 1.5, 1.5, 0.97),
            pad(2, "thru_hole", "circle", -13.45, 0, 1.5, 1.5, 0.97)]
    body = [(-11, -8), (9.5, -8), (11, -6.5), (11, -3.55), (14.25, -3.55), (14.25, 3.55), (11, 3.55), (11, 8), (-11, 8), (-11, 3.55), (-14.25, 3.55),
            (-14.25, -3.55), (-11, -3.55), (-11, -8)]
    # The space to keep free follows the ears: a screw of the module stands in each inner corner.
    keep = [(-11.3, -8.3), (11.3, -8.3), (11.3, -3.55), (16.65, -3.55), (16.65, 3.55), (11.3, 3.55), (11.3, 8.3), (-11.3, 8.3), (-11.3, 3.55), (-16.65, 3.55),
            (-16.65, -3.55), (-11.3, -3.55), (-11.3, -8.3)]
    # On the silkscreen the ears are left out: their line would cross the copper of the holes.
    # The signs of the cell are written on the board, not here: a "-" turned with the part becomes a "|", and reads "+" when it crosses a track.
    marks = [line([(-11.12, -3.2), (-11.12, -8.12), (9.55, -8.12), (11.12, -6.55), (11.12, -3.2)], "F.SilkS"),
             line([(-11.12, 3.2), (-11.12, 8.12), (11.12, 8.12), (11.12, 3.2)], "F.SilkS")]
    return footprint("CR2032_Holder_Universal", "CR2032 holder: Q&J CR2032-BS-6-1, Keystone 1060 or Keystone 1059", "smd", (0, -9.3), (0, 0),
                     *pads, line(body, "F.Fab", 0.1), *marks, line(keep, "F.CrtYd", 0.05))


def network_connector():
    """Hanrun HR911130A, 1 Gbit/s with its transformers (LCSC C54408).  Origin between the two posts, opening towards +Y.

    From "Mounting Pattern, Component Side View" of the maker, turned by half a turn.  The body stands 10.92 mm in front of the posts.
    """
    odd = [(5.715 - 2.54 * i, 8.89) for i in range(5)]
    even = [(4.445 - 2.54 * i, 6.35) for i in range(5)]
    # The numbers above are read on the drawing, whose opening is at the top.  Half a turn changes the sign of both axes.
    pads = [pad(1 + 2 * i, "thru_hole", "roundrect" if i == 0 else "circle", -x, -y, 1.5, 1.5, 0.9) for i, (x, y) in enumerate(odd)]
    pads += [pad(2 + 2 * i, "thru_hole", "circle", -x, -y, 1.5, 1.5, 0.9) for i, (x, y) in enumerate(even)]
    pads += [pad(n, "thru_hole", "circle", x, 4.9, 1.65, 1.65, 1.02) for n, x in ((11, -6.625), (12, -4.085), (13, 4.085), (14, 6.625))]
    pads += [pad("SH", "thru_hole", "circle", x, -3.05, 2.5, 2.5, 1.65) for x in (-7.745, 7.745)]
    pads += [pad("", "np_thru_hole", "circle", x, 0, 3.25, 3.25, 3.25) for x in (-5.715, 5.715)]
    back, front = -10.38, 10.92
    marks = [line([(-8.15, -4.6), (-8.15, back - 0.12), (8.15, back - 0.12), (8.15, -4.6)], "F.SilkS"),
             line([(-8.15, -1.5), (-8.15, 6.8)], "F.SilkS"), line([(8.15, -1.5), (8.15, 6.8)], "F.SilkS")]
    return footprint("RJ45_Hanrun_HR911130A", "RJ45 with transformers and LED, 1 Gbit/s, Hanrun HR911130A", "through_hole", (0, back - 1.3), (0, 2.5),
                     *pads, box(-8.02, back, 8.02, front, "F.Fab", 0.1), *marks, box(-9.25, back - 0.3, 9.25, front + 0.3, "F.CrtYd", 0.05))


def service_usb():
    """LAILAN LAIL-TYPE-A-4P-06Y-ZC, USB-A that looks up, 13.8 mm high (LCSC C55553059).  Origin in the middle of the four contacts.

    Contact 1 is on the left when the legs of the shell are below, seen from above.  The drawing of its sister LAIL-TYPE-A-4P-03Y-ZC numbers the
    contacts, and the usual order of a horizontal connector seen from its opening gives the same result.
    """
    pads = [pad(n, "thru_hole", "roundrect" if n == 1 else "circle", x, 0, 1.5, 1.5, 0.92) for n, x in ((1, -3.5), (2, -1), (3, 1), (4, 3.5))]
    pads += [pad("SH", "thru_hole", "circle", x, 2.4, 3.2, 3.2, 2.3) for x in (-6.57, 6.57)]
    # The opening has a collar of 14.5 x 7.2 mm, wider than the body: it is the space to keep free.
    marks = [line([(-7.37, 0.5), (-7.37, -2.58), (7.37, -2.58), (7.37, 0.5)], "F.SilkS"), line([(-7.37, 4.25), (-7.37, 4.86), (7.37, 4.86), (7.37, 4.25)], "F.SilkS")]
    return footprint("USB_A_LAIL_06Y_Vertical", "USB-A receptacle, vertical, LAILAN LAIL-TYPE-A-4P-06Y-ZC", "through_hole", (0, -3.6), (0, 6),
                     *pads, box(-6.55, -1.72, 6.55, 4, "F.Fab", 0.1), *marks, box(-8.4, -2.8, 8.4, 5.1, "F.CrtYd", 0.05))


def shortened(library_name, limit):
    """Footprint of the KiCad library "Connector_USB" whose silkscreen stops at ``limit`` (mm, axis Y), before the edge of the board.

    The opening of these connectors passes the edge, and manufacturers refuse ink there.  Only lines of the silkscreen change.  The library of KiCad is
    licensed CC-BY-SA 4.0: its name stays in the description.
    """
    source = (KICAD / "Connector_USB.pretty" / f"{library_name}.kicad_mod").read_text(encoding="utf-8")

    def cut(match):
        """Shorten or remove one line; other layers are returned as they are."""
        block = match.group(0)
        if '"F.SilkS"' not in block:
            return block
        ys = [float(y) for y in re.findall(r"\((?:start|end) \S+ (\S+)\)", block)]
        if min(ys) >= limit:
            return ""
        return re.sub(r"\((start|end) (\S+) (\S+)\)", lambda m: f"({m[1]} {m[2]} {min(float(m[3]), limit):g})", block)
    result = re.sub(r"\t\(fp_line\n(?:\t\t.*\n)+\t\)\n", cut, source)
    if result == source:
        raise ValueError(f"{library_name}: no line was shortened, the library of KiCad has changed")
    result = result.replace(f'(footprint "{library_name}"', f'(footprint "{library_name}_Edge"', 1)
    return result.replace('(descr "', '(descr "KiCad library, silkscreen cut at the edge of the board. ', 1)


def main():
    """Write every footprint of the project library."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, make in (("CR2032_Holder_Universal", battery_holder), ("RJ45_Hanrun_HR911130A", network_connector), ("USB_A_LAIL_06Y_Vertical", service_usb)):
        (FOLDER / f"{name}.kicad_mod").write_text(make(), encoding="utf-8")
        print("footprint", name)
    for name, limit in (("USB_A_Molex_67643_Horizontal", 9.3), ("USB_C_Receptacle_HRO_TYPE-C-31-M-12", 3.3)):
        (FOLDER / f"{name}_Edge.kicad_mod").write_text(shortened(name, limit), encoding="utf-8")
        print("footprint", f"{name}_Edge")


if __name__ == "__main__":
    main()
