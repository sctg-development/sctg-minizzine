# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Draws the schematic of the mezzanine from ``design.py``: one A2 page, its symbol library and the project file.

    python3 gen_schematic.py

The connectors have labels, as a wire for each of the 200 contacts could not be read.  The protection of the cell has real wires: this is the
part that an auditor reads.  Identifiers are made from the names, so two runs write the same files.
"""
import json
import pathlib
import re
import uuid

import design
from module_pins import NAMES

HERE = pathlib.Path(__file__).resolve().parent
KICAD = HERE.parent / "kicad"
# Place of KiCad on macOS.  On another system, change it here and in gen_board.py.
STOCK = pathlib.Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols")
# STEP, in mm: unit of the places in design.py, and distance between two pins of a box.  KiCad joins a wire and a pin only when their ends are at the
# same point: both must be counted with the same step.
NAME, STEP = "minizzine", 2.54
TITLE = "Minizzine: mezzanine for Compute Module 5"

# Symbols of the KiCad libraries.  They are copied in the library of the project: a new KiCad cannot change this drawing.
COPIED = {"R": ("Device", "R"), "C": ("Device", "C"), "LED": ("Device", "LED"), "SCHOTTKY": ("Device", "D_Schottky"),
          "BATTERY": ("Device", "Battery_Cell"), "SOLDER_JUMPER": ("Jumper", "SolderJumper_2_Open"), "TEST_POINT": ("Connector", "TestPoint"),
          "BUTTON": ("Switch", "SW_Push"), "GND": ("power", "GND"), "+5V": ("power", "+5V"), "+3V3": ("power", "+3V3"),
          "PWR_FLAG": ("power", "PWR_FLAG")}
# Boxes drawn here: pins of the left side then of the right side, from top to bottom, as (number, name); "" leaves a gap.
BLOCKS = {
    "CM5_A": ([(n, NAMES[n]) for n in range(1, 101, 2)], [(n, NAMES[n]) for n in range(2, 101, 2)]),
    "CM5_B": ([(n, NAMES[n + 100]) for n in range(1, 101, 2)], [(n, NAMES[n + 100]) for n in range(2, 101, 2)]),
    "HEADER40": ([(n, str(n)) for n in range(1, 41, 2)], [(n, str(n)) for n in range(2, 41, 2)]),
    "RJ45": ([(2, "MDI0+"), (3, "MDI0-"), (4, "MDI1+"), (7, "MDI1-"), (5, "MDI2+"), (6, "MDI2-"), (8, "MDI3+"), (9, "MDI3-"), (1, "CT")],
             [(11, "GREEN_A"), (12, "GREEN_K"), "", (14, "YELLOW_A"), (13, "YELLOW_K"), "", (10, "CAP"), ("SH", "SHIELD")]),
    "SY6280": ([(5, "IN"), (4, "EN"), (3, "ISET")], [(1, "OUT"), "", (2, "GND")]),
    "USBLC6": ([(1, "IO1"), (2, "GND"), (3, "IO2")], [(6, "IO1"), (5, "VBUS"), (4, "IO2")]),
    "USB_A": ([(1, "VBUS"), (2, "D-"), (3, "D+"), (4, "GND")], [("SH", "SHIELD")]),
    # The plug can be turned, so the socket has most of its contacts twice: each one is drawn, as each one is a pad to join.
    "USB_C": ([("A4", "VBUS"), ("A9", "VBUS"), ("B4", "VBUS"), ("B9", "VBUS"), ("A6", "D+"), ("B6", "D+"), ("A7", "D-"), ("B7", "D-")],
              [("A5", "CC1"), ("B5", "CC2"), ("A8", "SBU1"), ("B8", "SBU2"), ("A1", "GND"), ("A12", "GND"), ("B1", "GND"), ("B12", "GND"), ("SH", "SHIELD")]),
}
# Half of the width of each box, in steps.  The names of both sides are written inside: a longer name needs a larger box.  The right pins and their
# labels follow.
HALF_WIDTH = {"CM5_A": 6, "CM5_B": 6, "HEADER40": 2, "RJ45": 5, "SY6280": 3, "USBLC6": 3, "USB_A": 4, "USB_C": 4}


def ident(*names):
    """Identifier made from names: the same drawing always gives the same file."""
    # gen_board.py calls this function too: the same identifier links a part of the board to its symbol.  Another prefix would break every link.
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "minizzine/" + "/".join(map(str, names))))


def parse(text):
    """KiCad text -> nested lists.  Quoted strings keep their quotes, so that ``dump`` writes them back as they were."""
    stack = [[]]
    for token in re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', text):
        if token == "(":
            stack.append([])
        elif token == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(token)
    # A KiCad file holds one list: the first element of the outer level.
    return stack[0][0]


def dump(node):
    """Nested lists -> KiCad text, on one line: KiCad accepts it, and nobody reads a symbol there."""
    return "(" + " ".join(dump(n) if isinstance(n, list) else n for n in node) + ")"


def stock_symbol(name):
    """Copy of a symbol of KiCad under the name used here.  Its units are renamed too: KiCad wants the same beginning."""
    library, original = COPIED[name]
    for node in parse((STOCK / f"{library}.kicad_sym").read_text(encoding="utf-8"))[1:]:
        if node[0] == "symbol" and node[1] == f'"{original}"':
            node[1] = f'"{name}"'
            for unit in node:
                if isinstance(unit, list) and unit[0] == "symbol":
                    unit[1] = unit[1].replace(f'"{original}_', f'"{name}_')
            return node
    raise LookupError(f"symbol {library}:{original} is not in this KiCad")


def block_symbol(name):
    """Box with its pins on two sides.  The origin is the first left pin; Y goes up, as in every symbol of KiCad."""
    # Every pin is "passive": the electrical rules then say nothing about two outputs on one net.  A wrong net on a box is found by check_netlist.py,
    # or by a person.
    half = HALF_WIDTH[name] * STEP
    font = "(effects (font (size 1.27 1.27)))"
    pins = []
    # The place of a pin is its free end, where the wire arrives: 0 on the left, and on the right the box plus one step of leg on each side.
    for side, column in zip((-1, 1), BLOCKS[name]):
        for row, one in enumerate(column):
            if one:
                number, label = one
                x, angle = (0, 0) if side < 0 else (2 * half + 2 * STEP, 180)
                pins.append(f'(pin passive line (at {x:g} {-row * STEP:g} {angle}) (length {STEP}) (name "{label}" {font}) (number "{number}" {font}))')
    # The box ends one step below the longest column, gaps included.
    low = -(max(map(len, BLOCKS[name])) - 1) * STEP - STEP
    return parse(f'(symbol "{name}" (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "J" (at 0 0 0) (hide yes) {font}) '
                 f'(property "Value" "{name}" (at 0 0 0) (hide yes) {font}) (property "Footprint" "" (at 0 0 0) (hide yes) {font}) '
                 f'(property "Datasheet" "" (at 0 0 0) (hide yes) {font}) (property "Description" "" (at 0 0 0) (hide yes) {font}) '
                 f'(symbol "{name}_0_1" (rectangle (start {STEP} {STEP}) (end {2 * half + STEP:g} {low:g}) (stroke (width 0.254) (type default)) '
                 f'(fill (type background)))) (symbol "{name}_1_1" {" ".join(pins)}))')


def pins_of(symbol):
    """``{number: (x, y, angle)}`` of the pins of a symbol, in its own axes."""
    result = {}

    def walk(node):
        if node[0] == "pin":
            # The order of the fields inside a pin is not promised by KiCad: they are found by their name.
            fields = {f[0]: f for f in node if isinstance(f, list)}
            result[fields["number"][1].strip('"')] = tuple(float(v) for v in fields["at"][1:4])
        for child in node:
            if isinstance(child, list):
                walk(child)
    walk(symbol)
    return result


def turned(x, y, rotation):
    """Point of a symbol (Y up) turned anticlockwise, given in the axes of the page (Y down)."""
    # Quarters of a turn only: KiCad accepts no other angle for a symbol.
    for _ in range(rotation // 90):
        x, y = -y, x
    return x, -y


def quote(text):
    """KiCad string.  A backslash is left as it is on purpose: the notes of design.py use ``\\\\n`` for a new line in KiCad."""
    return '"' + text.replace('"', '\\"') + '"'


class Page:
    """Elements of the drawing, in the order of their creation."""

    def __init__(self):
        """Empty page; ``root`` identifies it in the paths of the parts."""
        self.items, self.root, self.power = [], ident("root"), 0

    def symbol(self, name, ref, value, x, y, rotation=0, fields=(), texts=None, dnp=False, bom=True, pins=(), hidden=False):
        """Place a symbol.  ``texts``: places of the reference and of the value, with their alignment."""
        # Default for the small upright parts: two lines on the right, clear of the body.  In mm.
        texts = texts or ((x + 2.2, y - 0.9, "left"), (x + 2.2, y + 1.1, "left"))
        # 1.27 mm: the usual text of KiCad.  The braces receive the alignment.
        effects = '(effects (font (size 1.27 1.27)){} )'
        lines = [f'(symbol (lib_id "{NAME}:{name}") (at {x:g} {y:g} {rotation}) (unit 1) (exclude_from_sim no) (in_bom {"yes" if bom else "no"}) '
                 f'(on_board yes) (dnp {"yes" if dnp else "no"}) (uuid "{ident(ref)}")']
        shown = (("Reference", ref, texts[0], hidden), ("Value", value, texts[1], False))
        for key, content, (tx, ty, side), hide in shown:
            # On a part turned by 90 degrees KiCad reads the alignment from the other end of the text.
            side = {"left": "right", "right": "left"}.get(side, side) if rotation == 90 else side
            align = f" (justify {side})" if side != "center" else ""
            # KiCad turns the texts of a part with it: an angle equal to the rotation brings them back to horizontal.
            angle = rotation % 180
            lines.append(f'(property "{key}" {quote(content)} (at {tx:g} {ty:g} {angle}) {"(hide yes)" if hide else ""} {effects.format(align)})')
        for key, content in fields:
            lines.append(f'(property "{key}" {quote(content)} (at {x:g} {y:g} 0) (hide yes) {effects.format("")})')
        # Without these lines KiCad would give random identifiers to the pins at the first save, and the file would change.
        lines += [f'(pin "{number}" (uuid "{ident(ref, number)}"))' for number in pins]
        # The reference is read here and not in the property above: ``root`` must be the identifier of the page.
        lines.append(f'(instances (project "{NAME}" (path "/{self.root}" (reference "{ref}") (unit 1)))))')
        self.items.append(" ".join(lines))

    def supply(self, net, x, y, direction):
        """Supply symbol whose drawing leaves the point in ``direction``: 0 right, 90 up, 180 left, 270 down."""
        self.power += 1
        # The library draws the ground downwards and the supplies upwards: the rotation starts from there.
        down = net == "GND"
        rotation = (direction - (270 if down else 90)) % 360
        # The text is placed by hand past the end of the symbol, or it would lie on the drawing when the symbol is turned.
        place = {0: (x + 4, y, "left"), 180: (x - 4, y, "right"), 90: (x, y - 4.6, "center"), 270: (x, y + 4.8, "center")}[direction]
        # A reference that starts with # is not a part: KiCad leaves it out of the net list and of the parts list.
        self.symbol(net, f"#PWR{self.power:03d}", net, x, y, rotation, texts=(place, place), pins=("1",), hidden=True, bom=False)

    def label(self, net, x, y, angle):
        """Name of a net.  ``angle``: 0 when the text goes to the right, 180 to the left, 90 up, 270 down."""
        side = "right" if angle in (180, 270) else "left"
        self.items.append(f'(label {quote(net)} (at {x:g} {y:g} {angle}) (effects (font (size 1.27 1.27)) (justify {side} bottom)) '
                          f'(uuid "{ident("label", net, x, y)}"))')

    def wire(self, points):
        """Wire through points, in mm.  One element for each straight part, as KiCad has no wire with corners."""
        for a, b in zip(points, points[1:]):
            # A point given twice is not a wire: nothing is drawn.
            if a != b:
                self.items.append(f'(wire (pts (xy {a[0]:g} {a[1]:g}) (xy {b[0]:g} {b[1]:g})) (stroke (width 0) (type default)) '
                                  f'(uuid "{ident("wire", *a, *b)}"))')


def draw(page, library):
    """Place every part of ``design`` with its labels, supplies and open pins."""
    for ref, one in design.PARTS.items():
        name, (cx, cy) = one["symbol"], one["place"]
        x, y = cx * STEP, cy * STEP
        pins = pins_of(library[name])
        # A pin forgotten in design.py would stay open without a word: both lists must agree, an open pin is written ``None``.
        if set(pins) != set(one["pins"]):
            raise ValueError(f"{ref}: pins of the symbol and of the design differ: {sorted(set(pins) ^ set(one['pins']))}")
        # The places of the texts depend on the outline of the symbol, in mm.  They keep the reference and the value away from its wires; they have no
        # electrical meaning.  The boxes have theirs above, in the middle.
        texts = None
        if name in BLOCKS:
            middle = x + (HALF_WIDTH[name] + 1) * STEP
            texts = ((middle, y - 2 * STEP - 1.4, "center"), (middle, y - STEP - 1.0, "center"))
        elif one["rotation"] in (90, 180, 270) and name not in ("LED",):
            texts = ((x, y - 4.2, "center"), (x, y - 2.4, "center"))
        # Their wire leaves upwards: the texts go to the right.  The LED are turned but stay in this case, as their resistor is above them.
        elif name in ("LED", "BATTERY"):
            texts = ((x + 3.2, y - 0.9, "left"), (x + 3.2, y + 1.1, "left"))
        elif name == "TEST_POINT":
            texts = ((x, y - 7.4, "center"), (x, y - 5.6, "center"))
        elif name == "SOLDER_JUMPER":
            texts = ((x, y - 4, "center"), (x, y - 2.3, "center"))
        # LCSC and MPN feed the parts list of the assembler.  gen_board.py writes the same two fields: a difference would be reported by KiCad.
        fields = [("Footprint", one["footprint"]), ("Datasheet", ""), ("Description", ""), ("LCSC", one["lcsc"]), ("MPN", one["mpn"])]
        page.symbol(name, ref, one["value"], x, y, one["rotation"], fields, texts, one["dnp"], one["bom"], pins)
        for number, (px, py, angle) in pins.items():
            dx, dy = turned(px, py, one["rotation"])
            # Rounded: two sums that differ at the last digit would give two points, so an open wire.
            place, net = (round(x + dx, 4), round(y + dy, 4)), one["pins"][number]
            # A pin is described by the direction of its body: the wire leaves on the other side.
            away = (angle + 180 + one["rotation"]) % 360
            # These pins are reached by a wire of design.py, whose label gives the name.
            if number in one["wired"]:
                continue
            if name in BLOCKS and net:
                # A short wire keeps the name away from the number of the pin.
                end = (place[0] + (STEP if away == 0 else -STEP), place[1])
                page.wire([place, end])
                place = end
            if net is None:
                # Open on purpose: without this cross the electrical rules report the pin, and a real mistake would be lost among them.
                page.items.append(f'(no_connect (at {place[0]:g} {place[1]:g}) (uuid "{ident("nc", ref, number)}"))')
            elif net in design.POWER:
                page.supply(net, *place, int(away))
            else:
                page.label(net, *place, int(away))
    for net, points in design.WIRES:
        page.wire([(round(px * STEP, 4), round(py * STEP, 4)) for px, py in points])
    for px, py in design.JUNCTIONS:
        page.items.append(f'(junction (at {px * STEP:g} {py * STEP:g}) (diameter 0) (color 0 0 0 0) (uuid "{ident("junction", px, py)}"))')
    for net, px, py, angle in design.LABELS:
        page.label(net, px * STEP, py * STEP, angle)
    for i, net in enumerate(design.POWER):
        # The supplies come from another board: without these flags ERC would call them unsupplied.
        px, py = (166 + 8 * i) * STEP, 45 * STEP
        page.supply(net, px, py, 270 if net == "GND" else 90)
        # The flag stands on the same point as the supply symbol, on its other side, so no wire is needed.
        page.symbol("PWR_FLAG", f"#FLG{i + 1:02d}", "PWR_FLAG", px, py, 180 if net != "GND" else 0,
                    texts=((px, py, "center"), (px, py + (5.6 if net != "GND" else -5.2), "center")), pins=("1",), hidden=True, bom=False)
    for i, (content, px, py, size) in enumerate(design.NOTES):
        page.items.append(f'(text {quote(content)} (exclude_from_sim no) (at {px * STEP:g} {py * STEP:g} 0) (effects (font (size {size} {size}) '
                          f'{"(thickness 0.35) (bold yes)" if size > 2 else ""}) (justify left bottom)) (uuid "{ident("note", i)}"))')


def write_project():
    """Project file with the design rules of the manufacturer, and the tables of the local libraries.

    The project file is written only when it is absent: KiCad keeps its own settings there.
    """
    # In mm.  First the limits below which KiCad reports a fault, then the values that the tracks use: they are equal or a little larger (clearance
    # 0.16 for a limit of 0.15).  route_board.sh and finish_board.py repeat the clearance and the size of the vias: change them together.
    rules = {"board": {"design_settings": {"defaults": {}, "rules": {
        "min_clearance": 0.15, "min_track_width": 0.2, "min_via_diameter": 0.6, "min_via_annular_width": 0.15, "min_through_hole_diameter": 0.3,
        "min_hole_to_hole": 0.25, "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.2, "min_text_height": 0.8, "min_text_thickness": 0.12}}},
        "net_settings": {"classes": [
            {"name": "Default", "clearance": 0.16, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3, "diff_pair_width": 0.2,
             "diff_pair_gap": 0.2, "microvia_diameter": 0.3, "microvia_drill": 0.1, "wire_width": 6, "bus_width": 12, "line_style": 0,
             "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647}], "meta": {"version": 4}},
        "meta": {"filename": f"{NAME}.kicad_pro", "version": 3}, "sheets": [[ident("root"), "Root"]]}
    path = KICAD / f"{NAME}.kicad_pro"
    # So a new value in ``rules`` has no effect on an existing project: delete the file first, or make the same change in KiCad.
    if not path.exists():
        path.write_text(json.dumps(rules, indent=2) + "\n", encoding="utf-8")
    # KIPRJMOD is the folder of the project: the libraries are found on any computer, without a setting.
    (KICAD / "sym-lib-table").write_text(f'(sym_lib_table (version 7)\n  (lib (name "{NAME}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.kicad_sym")'
                                         '(options "")(descr "Symbols of this board"))\n)\n', encoding="utf-8")
    (KICAD / "fp-lib-table").write_text(f'(fp_lib_table (version 7)\n  (lib (name "{NAME}")(type "KiCad")(uri "${{KIPRJMOD}}/{NAME}.pretty")'
                                        '(options "")(descr "Footprints of this board"))\n)\n', encoding="utf-8")


def main():
    """Write the library, the page and the project."""
    KICAD.mkdir(parents=True, exist_ok=True)
    library = {name: stock_symbol(name) for name in COPIED} | {name: block_symbol(name) for name in BLOCKS}
    (KICAD / f"{NAME}.kicad_sym").write_text('(kicad_symbol_lib (version 20251024) (generator "minizzine") (generator_version "1.0")\n'
                                            + "\n".join(dump(s) for s in library.values()) + "\n)\n", encoding="utf-8")
    page = Page()
    draw(page, library)
    # The page holds its own copy of each symbol, under its full name.  KiCad draws this copy and compares it with the library.
    embedded = []
    for name, symbol in library.items():
        # A copy, because the library file keeps the short name.
        copy = list(symbol)
        copy[1] = f'"{NAME}:{name}"'
        embedded.append(dump(copy))
    # The date is written and not read from the clock: two runs must give the same file.  Change it with the revision.
    block = (f'(title_block (title "{TITLE}") (date "2026-12-31") (rev "A (draft)") (company "SCTG Development") '
             '(comment 1 "Draft - not for manufacturing") (comment 2 "CERN-OHL-S-2.0"))')
    (KICAD / f"{NAME}.kicad_sch").write_text(
        f'(kicad_sch (version 20260306) (generator "minizzine") (generator_version "1.0") (uuid "{page.root}") (paper "A2")\n{block}\n'
        f'(lib_symbols {" ".join(embedded)})\n' + "\n".join(page.items) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no))\n', encoding="utf-8")
    write_project()
    print(f"schematic: {len(design.PARTS)} parts, {len(design.nets())} nets")


if __name__ == "__main__":
    main()
