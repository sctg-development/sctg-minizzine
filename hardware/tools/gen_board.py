# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Places the parts of ``design.py`` on the board and draws the copper that needs judgement.  The router does the rest.

    <python of KiCad> gen_board.py <board.kicad_pcb> <net list exported from the schematic>

The net list only serves for the names that KiCad gives to the open pins: without them, its comparison with the schematic reports each one.

Frame: millimetres, origin at the upper left corner of the board seen from above, Y down.  It is the frame of a Raspberry Pi whose 40-pin
connector is at the top and whose network connector is on the right, so a place can be compared with its drawing.

Rules of the placement, explained in doc/mechanics.md:

* the module is UNDER the board, 1.5 mm away.  No part and no leg may be below it: ``MODULE`` is that area;
* the board, its four holes, the 40-pin connector, the network connector and the upper USB port are at the places of a Raspberry Pi 5;
* the analyser board covers everything up to x = 65: the service port, the LED and the network connector are beyond.
"""
import math
import pathlib
import sys

import pcbnew

from sctg_eda import logo

import design
from gen_schematic import ident, parse

HERE = pathlib.Path(__file__).resolve().parent
OWN = HERE.parent / "kicad" / "minizzine.pretty"
# Place of KiCad on macOS.  On another system, change it here and in gen_schematic.py.
LIBRARIES = pathlib.Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")

# All in mm.  Outline and four HAT holes are those of a Raspberry Pi 5: the analyser board and an existing enclosure rely on them.
WIDE, HIGH = 85.0, 56.0
CORNER = 3.0                                             # radius of the corners of a Raspberry Pi
MODULE = (0.5, 8.5, 55.5, 48.5)                          # x0, y0, x1, y1
HAT_HOLES = ((3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5))
# They come with the module: they move only with J1, J2 and MODULE.  check_module.py compares the contacts with the middle of these four holes.
MODULE_HOLES = ((4.0, 12.0), (52.0, 12.0), (4.0, 45.0), (52.0, 45.0))

# Reference: x, y, rotation (anticlockwise, as in KiCad).
PLACES = {
    # Not a choice: the two connectors are fixed by the module, J3, J4 and J6 by the Raspberry Pi 5.  An error on J1 or J2 gives a board on which the
    # module cannot be plugged.
    "J1": (25.5, 45.5, 180), "J2": (25.5, 11.5, 180),
    "J3": (8.37, 4.77, 90), "J4": (77.55, 45.75, 90), "J5": (76.0, 27.0, 0), "J6": (75.0, 12.5, 90), "J7": (12.3, 52.3, 0),
    # The cell and its protection, in the order of the current: holder, R1, D1, then the track to the module.
    "BT1": (58.5, 26.25, 270), "R1": (58.7, 44.15, 180), "D1": (58.5, 46.5, 180), "C7": (16.0, 38.9, 0),
    # C1 to C4 stand against the six 5 V contacts of J1, which end near (19, 47): the converter is on the other board, so the steps of current are
    # served here.  C5 and C6 do the same for the 3.3 V.
    "C1": (20.2, 52.6, 0), "C2": (20.2, 49.9, 0), "C3": (25.1, 53.45, 0), "C4": (29.0, 53.2, 0), "C5": (18.7, 41.3, 90), "C6": (21.4, 43.0, 0),
    # The knob passes the edge by 0.4 mm: a finger reaches it with the HAT in place.
    "SW1": (35.3, 54.3, 0),
    # Beyond x = 65, so that the LED stay visible beside the analyser board.
    "R2": (73.6, 35.3, 0), "D2": (78.1, 35.3, 180), "R3": (73.6, 33.1, 0), "D3": (78.1, 33.1, 180),
    # The two USB ports: U3 and U4 are the protections, in line between the module and the connector so that the pair passes through their pads
    # without a branch.  U1 and U2 are the switches, each one beside its capacitors.
    "U3": (70.1, 9.2, 0), "C10": (69.88, 13.3, 0), "U1": (65.5, 11.9, 180), "R6": (67.0, 6.5, 0), "C9": (69.8, 16.0, 0), "R8": (70.4, 6.5, 0),
    "U2": (69.6, 19.7, 0), "C12": (70.4, 23.0, 0), "U4": (76.0, 21.8, 270), "C11": (73.0, 19.5, 90), "R7": (80.4, 20.6, 0),
    # Network connector: its capacitor, and the two resistors of its LED.
    "C8": (65.65, 52.9, 90), "R4": (69.1, 33.1, 0), "R5": (69.1, 35.3, 0),
    # Programming port: U5 is on the axis of J7, for the same reason as U3.
    "U5": (12.3, 44.1, 270), "R9": (9.1, 44.1, 90), "R10": (15.0, 42.2, 90), "C13": (16.7, 42.2, 90),
    "R11": (11.6, 39.4, 0), "R12": (11.6, 37.2, 0), "JP2": (39.6, 39.6, 0),
    # Test points on the upper side: the module covers the lower one.
    "TP1": (11.9, 24.0, 0), "TP2": (11.9, 28.5, 0), "TP3": (26.9, 51.05, 0), "TP4": (4.2, 28.0, 0), "TP5": (11.9, 33.2, 0), "TP6": (43.4, 38.5, 0),
}
# 3D models of this project, for the footprints whose model KiCad does not have: name and height above the board.
MODELS = {"J1": [("Hirose_DF40C-100DS-0.4V_2x50_P0.4mm", 0)], "J2": [("Hirose_DF40C-100DS-0.4V_2x50_P0.4mm", 0)],
          "BT1": [("BatteryHolder_QJ_CR2032-BS-6-1_1x2032", 0), ("Battery_CR2032", 1.9)], "J4": [("RJ45_Hanrun_HR911130A_Horizontal", 0)],
          "J5": [("USB_A_LAILAN_LAIL-TYPE-A-4P-06Y-ZC_Vertical", 0)], "J7": [("USB_C_Receptacle_HRO_TYPE-C-31-M-12", 0)]}

# Texts of the silkscreen: (text, x, y, height, angle).
TEXTS = [("MINIZZINE", 28.0, 22.6, 2.2, 0), ("+", 63.0, 39.6, 1.6, 0), ("-", 62.7, 10.7, 1.6, 0),
         ("rev A - DRAFT", 28.0, 25.6, 1.2, 0), ("NOT FOR MANUFACTURING", 28.0, 27.6, 1.2, 0),
         ("CERN-OHL-S-2.0", 28.0, 29.6, 1.0, 0), ("KEYBOARD", 80.8, 18.4, 1.0, 0), ("SERVICE", 81.2, 23.4, 1.0, 0), ("PROG", 5.7, 50.2, 1.0, 90),
         ("BOOT", 40.2, 54.2, 1.0, 0), ("ACT", 82.8, 33.1, 0.8, 0), ("PWR", 82.8, 35.3, 0.8, 0), ("EEPROM LOCK", 41.0, 41.5, 0.8, 0)]
# Under the module: read by the person who is about to plug it.
TEXTS_BELOW = [("COMPUTE MODULE 5", 28.0, 26.0, 2.0, 0), ("with eMMC", 28.0, 29.2, 1.5, 0), ("no part, no solder here", 28.0, 32.0, 1.0, 0),
               ("J1", 38.6, 45.5, 1.0, 0), ("J2", 38.6, 11.5, 1.0, 0)]


# Logo of SCTG Development, below the name of the board: left, top and side in mm.  finish_board.py keeps the vias out of this square.
LOGO = (23.4, 31.0, 9.2)


def mm(value):
    """Millimetres -> unit of KiCad."""
    return pcbnew.FromMM(float(value))


def at(x, y):
    """Point of the board."""
    return pcbnew.VECTOR2I(mm(x), mm(y))


class Maker:
    """Board under construction."""

    def __init__(self, path, open_pins):
        """New board of four layers.  A fixed seed gives the same identifiers at each run.  ``open_pins``: see ``names_of_open_pins``."""
        # Any number is good, as long as it does not change: another one would change every identifier of the file.
        pcbnew.KIID.SeedGenerator(20261231)
        self.board = pcbnew.BOARD()
        self.board.SetFileName(str(path))
        self.board.SetCopperLayerCount(4)
        self.nets = {}
        for net in design.nets():
            # The labels of the only page put "/" before a name; the supplies are global and have none.
            item = pcbnew.NETINFO_ITEM(self.board, net if net in design.POWER else "/" + net)
            self.board.Add(item)
            self.nets[net] = item
        self.open_pins = open_pins

    def footprint(self, name):
        """Footprint ``library:name`` from this project or from KiCad."""
        library, part = name.split(":")
        folder = OWN if library == "minizzine" else LIBRARIES / f"{library}.pretty"
        found = pcbnew.FootprintLoad(str(folder), part)
        # KiCad returns nothing and says nothing for a wrong name: the part would be missing on the board.
        if found is None:
            raise LookupError(f"no footprint {name}")
        found.SetFPID(pcbnew.LIB_ID(library, part))
        return found

    def place(self, ref, one):
        """Place a part of the design and give its nets to its pads."""
        item = self.footprint(one["footprint"])
        item.SetReference(ref)
        item.SetValue(one["value"])
        self.board.Add(item)
        x, y, angle = PLACES[ref]
        item.SetPosition(at(x, y))
        # Turned over before the rotation: KiCad changes the angle when it turns a part over, and PLACES gives the final one.
        if one["side"] == "bottom":
            item.Flip(item.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        item.SetOrientationDegrees(angle)
        # Link with the symbol of the schematic.  Without it KiCad would see a part that is on the board only, and a symbol without a part.
        item.SetPath(pcbnew.KIID_PATH(f"/{ident(ref)}"))
        for field in ("LCSC", "MPN"):
            item.SetField(field, one[field.lower()])
            item.GetField(field).SetVisible(False)
        item.SetExcludedFromBOM(not one["bom"])
        for pad in item.Pads():
            net = one["pins"].get(pad.GetNumber())
            if net:
                pad.SetNet(self.nets[net])
            elif (ref, pad.GetNumber()) in self.open_pins:
                alone = pcbnew.NETINFO_ITEM(self.board, self.open_pins[ref, pad.GetNumber()])
                self.board.Add(alone)
                pad.SetNet(alone)
            if net == "GND" and ref in ("C1", "C2", "C13", "U1", "U2", "J7"):
                # These pads have no room for the spokes of a thermal relief.
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        # Only the pictures and the 3D export use them.  KIPRJMOD: the models travel with the project.
        if ref in MODELS:
            item.Models().clear()
            for name, height in MODELS[ref]:
                model = pcbnew.FP_3DMODEL()
                model.m_Filename = f"${{KIPRJMOD}}/minizzine.3dshapes/{name}.step"
                model.m_Offset = pcbnew.VECTOR3D(0, 0, height)
                item.Add3DModel(model)
        return item

    def hole(self, ref, x, y):
        """Hole for an M2.5 screw.  It exists on the board only, hence the attribute: KiCad would look for it on the schematic."""
        item = self.footprint("MountingHole:MountingHole_2.7mm_M2.5")
        item.SetReference(ref)
        item.Reference().SetVisible(False)
        item.SetPosition(at(x, y))
        item.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        self.board.Add(item)

    def outline(self):
        """Rectangle with round corners, one shape: KiCad takes it as a closed edge."""
        shape = pcbnew.PCB_SHAPE(self.board, pcbnew.SHAPE_T_RECT)
        shape.SetStart(at(0, 0))
        shape.SetEnd(at(WIDE, HIGH))
        shape.SetCornerRadius(mm(CORNER))
        shape.SetLayer(pcbnew.Edge_Cuts)
        shape.SetWidth(mm(0.1))
        self.board.Add(shape)

    def drawing(self, start, end, layer, width=0.12):
        """Straight line of a drawing layer."""
        shape = pcbnew.PCB_SHAPE(self.board, pcbnew.SHAPE_T_SEGMENT)
        shape.SetStart(at(*start))
        shape.SetEnd(at(*end))
        shape.SetLayer(layer)
        shape.SetWidth(mm(width))
        self.board.Add(shape)

    def text(self, content, x, y, height, angle, layer=pcbnew.F_SilkS):
        """Text of the silkscreen, mirrored when it is on the lower side."""
        item = pcbnew.PCB_TEXT(self.board)
        item.SetText(content)
        item.SetPosition(at(x, y))
        item.SetLayer(layer)
        item.SetTextSize(at(height, height))
        # At 0.8 mm, the smallest text of the rules, this gives 0.12 mm: also the smallest line that the rules accept.
        item.SetTextThickness(mm(height * 0.15))
        item.SetTextAngleDegrees(angle)
        item.SetMirrored(layer == pcbnew.B_SilkS)
        self.board.Add(item)

    def logo(self, left, top, side):
        """Logo of SCTG Development in the white ink of the upper side, in a square of ``side`` mm."""
        for outline in logo.shapes(pathlib.Path(__file__).with_name("logo_sctg.svg"), left, top, side):
            shape = pcbnew.PCB_SHAPE(self.board, pcbnew.SHAPE_T_POLY)
            shape.SetPolyShape(outline)
            shape.SetFilled(True)
            # No line around: it would close the narrow gaps between the diamonds.
            shape.SetWidth(0)
            shape.SetLayer(pcbnew.F_SilkS)
            self.board.Add(shape)

    def name_parts(self, placed):
        """Write each reference beside its part, at the first free place around it.

        A place is free when it touches no pad, no other part, no hole and no other text.  A reference that has no place raises ``ValueError``: a part
        without a name cannot be found again on a table.
        """
        # 0.8 mm: smallest text of the rules of the project.  ``taken``: rectangles (x0, y0, x1, y1) that a text may no longer touch.
        high, taken, homeless = 0.8, [], []

        def limits(box):
            return box.GetLeft() / 1e6, box.GetTop() / 1e6, box.GetRight() / 1e6, box.GetBottom() / 1e6
        # The courtyard and not the drawing of the part: it covers the pads and the space of the assembler, so a name stays visible after soldering.
        shapes = {ref: item.GetCourtyard(pcbnew.F_CrtYd) for ref, item in placed.items() if not item.IsFlipped()}
        bodies = {ref: limits(shape.BBox()) for ref, shape in shapes.items()}

        def on_part(box, ref):
            """The battery holder has the shape of a cross: its limits would forbid four free corners.  Hence these points of the text."""
            return any(shapes[ref].Contains(at(box[0] + (box[2] - box[0]) * i / 6, box[1] + (box[3] - box[1]) * j / 4)) for i in range(7) for j in range(5))
        # 2.6 mm: head of a screw, as in finish_board.py.  It would hide the text.
        taken += [(x - 2.6, y - 2.6, x + 2.6, y + 2.6) for x, y in HAT_HOLES + MODULE_HOLES]
        for item in self.board.GetDrawings():
            if item.GetLayer() == pcbnew.F_SilkS:
                edge = limits(item.GetBoundingBox())
                taken.append((edge[0] - 0.15, edge[1] - 0.15, edge[2] + 0.15, edge[3] + 0.15))
        for ref, item in placed.items():
            text = item.Reference()
            text.SetTextSize(at(high, high))
            text.SetTextThickness(mm(0.12))
            text.SetKeepUpright(True)
            if item.IsFlipped():
                text.SetVisible(False)                   # written by TEXTS_BELOW
                continue
            x0, y0, x1, y1 = bodies[ref]
            # Estimated width of the text, 0.78 of its height for each letter.  With a smaller value, two names could touch each other.
            wide = 0.78 * high * len(ref)
            # Order of preference: above, below, right, left, then turned; in the middle of the side first, then away from it.
            choices = []
            for slide in (0, 0.25, -0.25, 0.5, -0.5):
                cx, cy = (x0 + x1) / 2 + slide * (x1 - x0), (y0 + y1) / 2 + slide * (y1 - y0)
                for gap in (0.1, 0.5):
                    choices += [(cx, y0 - high / 2 - gap, 0), (cx, y1 + high / 2 + gap, 0), (x1 + wide / 2 + gap, cy, 0), (x0 - wide / 2 - gap, cy, 0),
                                (x1 + high / 2 + gap, cy, 90), (x0 - high / 2 - gap, cy, 90)]
            # In a crowded corner, any place around the part, the nearest first.  Above 2.5 mm nobody could say which part is named.
            far = [(max(x0 - x, 0, x - x1) + max(y0 - y, 0, y - y1), x, y, angle) for angle in (0, 90)
                   for x in (x0 - 2.5 + 0.2 * i for i in range(int((x1 - x0 + 5) / 0.2) + 1)) for y in (y0 - 2.5 + 0.2 * j for j in range(int((y1 - y0 + 5) / 0.2) + 1))]
            choices += [one[1:] for one in sorted(far) if one[0] > high / 2]
            for x, y, angle in choices:
                half_x, half_y = (wide / 2, high / 2) if angle == 0 else (high / 2, wide / 2)
                box = (x - half_x, y - half_y, x + half_x, y + half_y)
                # Ink too near the edge is cut or refused by the manufacturer.
                inside = box[0] > 0.4 and box[1] > 0.4 and box[2] < WIDE - 0.4 and box[3] < HIGH - 0.4
                if inside and not any(box[0] < b[2] and box[2] > b[0] and box[1] < b[3] and box[3] > b[1] for b in taken) \
                        and not any(on_part(box, other) for other in shapes if other != ref):
                    text.SetPosition(at(x, y))
                    text.SetTextAngleDegrees(angle)
                    taken.append((box[0] - 0.15, box[1] - 0.15, box[2] + 0.15, box[3] + 0.15))
                    break
            else:
                homeless.append(ref)
        if homeless:
            raise ValueError(f"no room for the references {homeless}")

    def track(self, net, points, width, layer):
        """Locked track through ``points``: the router keeps what is locked."""
        for a, b in zip(points, points[1:]):
            item = pcbnew.PCB_TRACK(self.board)
            item.SetStart(at(*a))
            item.SetEnd(at(*b))
            item.SetWidth(mm(width))
            item.SetLayer(layer)
            item.SetNet(self.nets[net])
            item.SetLocked(True)
            self.board.Add(item)

    def via(self, net, x, y):
        """Locked via, 0.6 / 0.3 mm: the standard size of the manufacturer."""
        item = pcbnew.PCB_VIA(self.board)
        item.SetPosition(at(x, y))
        item.SetWidth(mm(0.6))
        item.SetDrill(mm(0.3))
        item.SetNet(self.nets[net])
        item.SetLocked(True)
        self.board.Add(item)

    def area(self, net, points, layer, priority=0, solid=False, clearance=0.2):
        """Copper area.  ``solid``: joined to the pads by their whole edge, for the large currents."""
        zone = pcbnew.ZONE(self.board)
        zone.SetNet(self.nets[net])
        zone.SetLayer(layer)
        # Where two areas cover the same place, the higher priority wins: the 5 V areas (5) are cut out of the ground (0).
        zone.SetAssignedPriority(priority)
        zone.SetLocalClearance(mm(clearance))
        zone.SetMinThickness(mm(0.2))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
        zone.SetThermalReliefGap(mm(0.2))
        zone.SetThermalReliefSpokeWidth(mm(0.3))
        # A piece of copper that touches nothing has no use and no defined voltage: KiCad removes all of them, whatever their size.
        zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        outline = zone.Outline()
        outline.NewOutline()
        for x, y in points:
            outline.Append(mm(x), mm(y))
        self.board.Add(zone)


def names_of_open_pins(path):
    """``{(reference, pin): name}`` for the pins left open on purpose.  ``path``: net list written by kicad-cli."""
    result = {}
    for node in next(n for n in parse(pathlib.Path(path).read_text(encoding="utf-8")) if n[0] == "nets")[1:]:
        fields = {f[0]: f for f in node if isinstance(f, list)}
        name = fields["name"][1].strip('"')
        if name.startswith("unconnected-"):
            pin = {f[0]: f[1].strip('"') for f in fields["node"] if isinstance(f, list)}
            result[pin["ref"], pin["pin"]] = name
    return result


def ground_of_module(maker, connector, vias):
    """Ground of a module connector: a spine between its two rows, with vias.

    The contacts are 0.4 mm apart and a via needs 0.8 mm: a via for each contact does not fit outside the rows, where the signals leave.
    The room between the rows is free on every layer, so all the ground contacts meet there.  ``vias``: their places along the spine: J1
    and J2 leave the way to the signals that pass there on the upper side.
    """
    pads = [p for p in connector.Pads() if p.GetNetname() == "GND"]
    middle = connector.GetPosition().y / 1e6
    columns = sorted({round(p.GetPosition().x / 1e6, 3) for p in pads})
    maker.track("GND", [(columns[0], middle), (columns[-1], middle)], 0.5, pcbnew.B_Cu)
    for pad in pads:
        x, y = pad.GetPosition().x / 1e6, pad.GetPosition().y / 1e6
        maker.track("GND", [(x, y), (x, middle)], 0.2, pcbnew.B_Cu)
    for x in vias:
        maker.via("GND", x, middle)


def supply_of_module(maker):
    """5 V from the 40-pin connector to the six contacts of the module.

    The second inner layer has an area of 5 V under the left side and along the top; elsewhere it is ground.  The six contacts stand side by side:
    one area joins them to a field of vias, among the capacitors.
    """
    maker.area("+5V", [(17.95, 46.2), (20.25, 46.2), (20.25, 47.6), (22.6, 47.6), (22.6, 51.9), (28.9, 51.9), (28.9, 54.9), (18.6, 54.9), (18.6, 48.1),
                       (17.95, 47.8)], pcbnew.B_Cu, 5, solid=True)
    maker.area("+5V", [(17.8, 47.6), (22.6, 47.6), (22.6, 51.9), (24.6, 51.9), (24.6, 54.8), (17.8, 54.8)], pcbnew.F_Cu, 5, solid=True)
    # The whole current of the module goes through these vias, from the inner layer to both outer areas: several share it.  They stand in the copper
    # between the pads, as solder would flow away through a via in a pad.
    for x, y in ((19.2, 48.35), (20.3, 48.35), (19.1, 51.25), (20.2, 51.25), (20.2, 49.9), (20.2, 52.6), (25.1, 53.2), (19.2, 54.3), (22.6, 54.3), (28.2, 54.4)):
        maker.via("+5V", x, y)
    # Ground of C1 and C2, which the 5 V area surrounds: two vias to the planes, between the two parts.
    for x in (21.9, 22.7):
        maker.via("GND", x, 51.25)
    maker.track("GND", [(22.7, 51.25), (21.7, 51.25)], 0.5, pcbnew.F_Cu)
    maker.track("GND", [(21.7, 49.9), (21.7, 52.6)], 0.5, pcbnew.F_Cu)
    maker.track("+5V", [(26.9, 51.05), (28.2, 52.35), (28.2, 54.4)], 0.5, pcbnew.F_Cu)
    # Right side: the two USB switches and their capacitors.
    for x, y in ((66.2, 14.75), (67.1, 14.75), (63.2, 12.85)):
        maker.via("+5V", x, y)
    maker.track("+5V", [(66.2, 14.75), (67.1, 14.75), (68.33, 16.0), (69.63, 17.6), (70.4, 17.6), (70.74, 18.0), (70.74, 18.75)], 0.6, pcbnew.F_Cu)
    # Narrower than before: it turns around the corner of U2 to reach its input capacitor, C11.
    maker.track("+5V", [(70.74, 18.75), (71.6, 18.92), (71.77, 19.1), (71.77, 20.65), (72.1, 20.98), (73.0, 20.98)], 0.35, pcbnew.F_Cu)
    maker.track("+5V", [(63.2, 12.85), (64.36, 12.85)], 0.5, pcbnew.F_Cu)
    # An L: the left side, under J3, and the top as far as the USB switches.  A 5 V via outside this line, as the one at (28.2, 54.4), only joins the
    # two outer layers.  On the right of x = 27.2 and below, this layer is ground: the network pairs of the lower side have it as reference, so do not
    # extend the 5 V there.
    maker.area("+5V", [(0.6, 0.6), (74.5, 0.6), (74.5, 15.2), (62.7, 15.2), (62.7, 6.8), (27.2, 6.8), (27.2, 55.4), (0.6, 55.4)], pcbnew.In2_Cu, 5)


def beside(points, distance):
    """Line parallel to ``points``, at ``distance`` on the left of the travel (negative: on the right)."""
    result = []
    for i, (x, y) in enumerate(points):
        normals = []
        for a, b in ((points[i - 1] if i else None, points[i]), (points[i], points[i + 1] if i + 1 < len(points) else None)):
            if a and b:
                long = math.hypot(b[0] - a[0], b[1] - a[1])
                normals.append(((b[1] - a[1]) / long, (a[0] - b[0]) / long))
        nx, ny = sum(n[0] for n in normals) / len(normals), sum(n[1] for n in normals) / len(normals)
        # In a corner the mean normal is too short: the division brings the line back to its distance from both sides.
        square = nx * nx + ny * ny
        result.append((x + distance * nx / square, y + distance * ny / square))
    return result


def pair(maker, name, layer, middle, left, width, before=((), ()), after=((), ())):
    """Differential pair along ``middle``.  ``left``: which one, "P" or "N", is on the left of the travel.

    ``before`` and ``after``: points added at each end, for the left track then for the right one.  They join a pad or a via.  The gap is 0.2 mm;
    at the contacts of the module, 0.4 mm apart, the tracks become 0.2 mm wide, as their pads.
    """
    # The middles of the two tracks are one width and one gap apart, so each one is at half of that from the line.
    for index, sign in enumerate((1, -1)):
        net = f"{name}_{left if sign > 0 else 'PN'.replace(left, '')}"
        line = beside(middle, sign * (width + 0.2) / 2)
        maker.track(net, line, width, layer)
        if before[index]:
            maker.track(net, [*before[index], line[0]], 0.2, layer)
        if after[index]:
            maker.track(net, [line[-1], *after[index]], min(width, 0.2), layer)


def network_pairs(maker):
    """Four pairs of the network, 100 ohm: 0.23 mm wide, 0.2 mm apart, 0.21 mm above a ground plane (calculated, see doc/board.md).

    ETH2 and ETH3 leave the outer row and stay on the lower side.  ETH0 and ETH1 leave the inner row, change side at once, and ETH0 goes back
    between the two rows of J1.  In this order no pair crosses another one on its own layer.
    """
    # 0.23 and the gap of 0.2 in ``pair`` belong to the stack written by ``rules``: another prepreg or another manufacturer asks for a new
    # calculation.  In each call, the numbers with two decimals near 47.04 and 43.96 are the outer and inner contacts of J1; 68.66 and 71.2 are the
    # two rows of pins of J4.
    upper, lower, w = pcbnew.F_Cu, pcbnew.B_Cu, 0.23
    pair(maker, "ETH3", lower, [(34.7, 48.0), (34.7, 48.25), (37.4, 48.25), (44.2, 41.45), (44.55, 41.1), (67.0, 41.1)], "P", w,
         (((34.9, 47.04), (34.9, 47.9)), ((34.5, 47.04), (34.5, 47.9))),
         # P goes around contact 9 to reach contact 8 behind it.
         (((67.6, 40.25), (69.6, 40.25), (69.93, 40.6), (69.93, 41.6), (70.9, 42.575), (71.2, 42.575)), ((68.66, 41.305),)))
    pair(maker, "ETH2", lower, [(33.5, 48.0), (33.5, 49.1), (62.0, 49.1), (65.35, 45.75), (67.0, 45.75)], "N", w,
         (((33.7, 47.04), (33.7, 47.9)), ((33.3, 47.04), (33.3, 47.9))), (((67.6, 45.115), (71.2, 45.115)), ((67.6, 46.385), (68.66, 46.385))))
    # ETH1: the vias stand on the right of the contacts, so that ETH0 passes on their left.
    for net, x, start in (("ETH1_N", 34.75, 34.5), ("ETH1_P", 35.55, 34.9)):
        maker.track(net, [(start, 43.96), (start, 43.2 if x > 35 else 42.9), (x, 42.7), (x, 42.6)], 0.2, lower)
        maker.via(net, x, 42.6)
    pair(maker, "ETH1", upper, [(36.6, 42.0), (37.6, 42.0), (43.9, 48.3), (61.5, 48.3), (64.05, 45.75), (66.2, 45.75)], "N", w,
         (((34.75, 42.6), (35.565, 41.785)), ((35.55, 42.6), (35.935, 42.215))),
         (((67.3, 44.55), (68.0, 43.845), (68.66, 43.845)), ((67.3, 46.95), (68.0, 47.655), (71.2, 47.655))))
    for net, x, start in (("ETH0_N", 33.9, 33.7), ("ETH0_P", 33.1, 33.3)):
        maker.track(net, [(start, 43.96), (start, 42.8), (x, 42.5), (x, 42.4)], 0.2, lower)
        maker.via(net, x, 42.4)
    pair(maker, "ETH0", upper, [(33.5, 43.2), (33.5, 49.56), (66.9, 49.56)], "N", w,
         (((33.9, 42.4), (33.715, 42.8)), ((33.1, 42.4), (33.285, 42.8))), (((67.5, 48.925), (68.66, 48.925)), ((67.5, 50.195), (71.2, 50.195))))


def header_signals(maker):
    """The 28 signals between J1 and the 40-pin connector, without any crossing.

    The module gives them in the order of the connector: its inner row holds the odd pins, its outer row the even pins.  So each row opens like
    a fan on its own side of the board.  The odd signals change side before the USB pairs, which cross the board on the lower side.
    """
    upper, lower = pcbnew.F_Cu, pcbnew.B_Cu
    # 35.3 below is the place of the contacts 1 and 2 of J1, in mm: the next ones go to the left, two for each step of 0.4 mm.
    contact = {net: int(pin) for pin, net in design.PARTS["J1"]["pins"].items() if net}
    odd, even = [], []
    for pin, net in design.PARTS["J3"]["pins"].items():
        if net not in design.POWER:
            column = 8.37 + 2.54 * ((int(pin) - 1) // 2)
            (odd if int(pin) % 2 else even).append((35.3 - 0.4 * ((contact[net] - 1) // 2), column, net))

    def fan(rows, first, step):
        """Height of the bend of each track.  The outermost ones bend first, or two oblique tracks would be too near: 0.4 mm becomes 0.28."""
        # The tracks that go to the left and those that go to the right are counted apart: they move away from each other.
        left, right = [r for r in sorted(rows) if r[1] < r[0]], [r for r in sorted(rows, reverse=True) if r[1] >= r[0]]
        return {net: first + step * rank for side in (left, right) for rank, (_, _, net) in enumerate(side)}

    def beside_screw(column):
        """Points of the way around the head of the screw in H6.  Three tracks pass on its left and three on its right, 0.4 mm apart.

        The table has five lines: the sixth track, at 55.36, is already far enough and stays straight.  Each line: column of the track, place where
        it passes the screw, and height where it comes back.
        """
        for number, place, back in ((49.01, 48.6, 9.3), (50.28, 49.0, 9.5), (51.55, 49.4, 9.7), (52.82, 54.55, 9.7), (54.09, 54.95, 9.5)):
            if abs(column - number) < 0.01:
                shift = abs(place - column)
                return [(column, 17.2), (place, 17.2 - shift), (place, back), (column, back - shift)]
        return []

    bends = fan(odd, 43.2, -0.13)
    for start, column, net in odd:
        bend = bends[net]
        maker.track(net, [(start, 43.96), (start, bend), (column, bend - abs(column - start)), (column, 19.1)], 0.2, lower)
        maker.via(net, column, 19.1)
        maker.track(net, [(column, 19.1), *beside_screw(column), (column, 4.77)], 0.2, upper)

    # The outer row goes under the connector through the upper side.  8 signals pass on the right of a ground via, 5 on its left.
    even.sort(reverse=True)
    ways = [31.52 - 0.58 * i for i in range(8)] + [26.34 - 0.58 * i for i in range(5)]
    # The 100 mm only tell ``fan`` on which side the track goes, also when the way is nearly above the contact.  It is not a place.
    bends = fan([(start, way + (100 if way > start else -100), net) for (start, _, net), way in zip(even, ways)], 47.5, 0.11)
    for rank, ((start, pin, net), way) in enumerate(zip(even, ways)):
        # Two rows of vias: a track needs 0.56 mm to pass beside one.
        low = 49.7 if rank % 2 else 48.95
        maker.track(net, [(start, 47.04), (start, bends[net]), (way, bends[net] + abs(way - start)), (way, low)], 0.2, lower)
        maker.via(net, way, low)
        column = pin - 1.27                              # between two odd pins
        maker.track(net, [(way, low), (way, 42.6), (column, 42.6 - abs(column - way)), *beside_screw(column), (column, 3.5), (pin, 2.23)], 0.2, upper)


def slow_signals(maker):
    """3.3 V, and the few slow signals whose way out must be kept before the router starts."""
    upper, lower = pcbnew.F_Cu, pcbnew.B_Cu
    # 3.3 V: below the 40-pin connector, then down to the resistors of the LED.
    maker.track("+3V3", [(8.37, 4.77), (10.35, 6.75), (26.71, 6.75), (28.69, 4.77)], 0.5, lower)
    maker.track("+3V3", [(26.71, 6.75), (62.4, 6.75)], 0.5, lower)
    maker.via("+3V3", 62.4, 6.75)
    maker.track("+3V3", [(62.4, 6.75), (62.4, 27.4), (68.1, 33.1)], 0.5, upper)
    # From pin 1 of J3 towards the module, along the left side.  The router makes the last part.
    maker.track("+3V3", [(8.37, 4.77), (8.37, 31.2)], 0.5, upper)
    # Lock of the start-up memory: between the signals of J3 and the first network pair.
    maker.track("EEPROM_nWP", [(31.7, 43.96), (31.7, 43.4), (32.05, 43.05), (32.2, 43.05)], 0.2, lower)
    maker.via("EEPROM_nWP", 32.2, 43.05)
    maker.track("EEPROM_nWP", [(32.2, 43.05), (32.2, 42.46), (35.06, 39.6), (38.95, 39.6)], 0.2, upper)
    # Radio switch: its contact is shut in between the 5 V area and J7, so its way to the upper side is kept.
    maker.track("WL_nDIS", [(17.7, 47.04), (17.7, 48.3)], 0.2, lower)
    maker.via("WL_nDIS", 17.7, 48.3)
    # LED of the network connector and of the module: below the network pairs, then along the edge of the board, outside the screw H4.
    maker.track("ETH_nLED3", [(32.5, 47.04), (32.5, 47.5), (32.85, 47.85), (32.85, 49.5), (33.15, 49.8), (66.5, 49.8), (66.9, 50.2), (69.4, 50.2), (70.5, 51.3),
                              (74.0, 51.3), (75.9, 49.4), (82.0, 49.4), (82.45, 49.835)], 0.2, lower)
    maker.track("ETH_nLED2", [(32.1, 47.04), (32.1, 47.65), (32.44, 47.99), (32.44, 54.3), (33.34, 55.2), (81.5, 55.2), (83.75, 52.95), (83.75, 42.6),
                              (82.82, 41.665), (82.45, 41.665)], 0.2, lower)
    maker.track("LED_nACT", [(31.3, 47.04), (31.3, 47.65), (32.08, 48.43), (32.08, 54.45), (33.19, 55.56), (81.65, 55.56), (84.2, 53.01), (84.2, 34.6),
                             (83.1, 33.5), (81.4, 33.5), (81.2, 33.3)], 0.2, lower)
    # The LED is on the upper side: the track that follows the edge below comes up here, beside D3.
    maker.via("LED_nACT", 81.2, 33.3)
    maker.track("LED_nACT", [(81.2, 33.3), (78.89, 33.1)], 0.2, upper)

    # USB switches: the router would put its vias in their pads, and the solder would flow away.  These ways out leave it no reason to.
    maker.track("VBUS_EN", [(64.36, 10.95), (63.15, 10.95)], 0.2, upper)
    maker.via("VBUS_EN", 63.15, 10.95)
    maker.track("VBUS_S", [(68.46, 18.75), (67.2, 18.75)], 0.6, upper)
    maker.via("VBUS_S", 67.2, 18.75)
    maker.track("VBUS_S", [(67.2, 18.75), (67.2, 23.0)], 0.6, lower)
    maker.via("VBUS_S", 67.2, 23.0)
    maker.track("VBUS_S", [(67.2, 23.0), (68.92, 23.0)], 0.6, upper)


def cell_supply(maker):
    """Track of the protected cell, from D1 to the module: around the signals of J3, where nothing crosses it."""
    # Only the parts that need a judgement are drawn: the router joins the ends that stay open, to the holder, to C7, to TP5 and to the module.  CELL
    # and CELL_R are short and on the upper side: nothing may come between the holder and R1 (doc/battery.md).
    maker.track("CELL", [(58.5, 41.7), (60.16, 43.0), (60.16, 44.15)], 0.3, pcbnew.F_Cu)
    maker.track("CELL_R", [(57.24, 44.15), (57.24, 46.3), (57.45, 46.5)], 0.3, pcbnew.F_Cu)
    # Beside D1 and not in its pad, where the solder would flow away through the hole.
    maker.track("VBAT", [(59.55, 46.5), (60.6, 46.5)], 0.2, pcbnew.F_Cu)
    maker.via("VBAT", 60.6, 46.5)
    maker.track("VBAT", [(60.6, 46.5), (59.6, 45.5), (56.3, 45.5)], 0.2, pcbnew.B_Cu)
    maker.via("VBAT", 56.3, 45.5)
    maker.track("VBAT", [(56.3, 45.5), (55.95, 45.5)], 0.2, pcbnew.F_Cu)
    maker.track("VBAT", [(55.95, 45.5), (55.95, 18.8), (56.3, 18.4)], 0.2, pcbnew.F_Cu)
    maker.via("VBAT", 56.3, 18.4)
    maker.track("VBAT", [(56.3, 18.4), (9.3, 18.4), (9.3, 31.7)], 0.2, pcbnew.B_Cu)


def usb_pairs(maker):
    """Three USB pairs, 90 ohm: 0.3 mm wide, 0.2 mm apart.  They cross the board on the lower side, the signals of J3 on the upper one."""
    upper, lower, w = pcbnew.F_Cu, pcbnew.B_Cu, 0.3
    # Keyboard, contacts 134 and 136.  The pair arrives with P below, the connector wants it above: P changes side first and passes over N.
    pair(maker, "USBK_D", lower, [(28.7, 9.0), (28.7, 8.3), (62.9, 8.3)], "N", w, (((28.5, 9.96), (28.5, 9.2)), ((28.9, 9.96), (28.9, 9.2))),
         (((63.7, 8.05), (64.5, 8.85), (65.4, 8.85)), ((63.3, 8.95),)))
    maker.via("USBK_D_P", 63.3, 8.95)
    maker.via("USBK_D_N", 65.4, 8.85)
    maker.track("USBK_D_P", [(63.3, 8.95), (64.25, 8.0), (67.4, 8.0), (67.65, 8.25), (68.96, 8.25)], 0.3, upper)
    maker.track("USBK_D_N", [(65.4, 8.85), (66.9, 8.85), (68.2, 10.15), (68.96, 10.15)], 0.3, upper)
    maker.track("USBK_D_P", [(71.24, 8.25), (73.6, 8.25), (73.85, 8.0), (75.0, 8.0)], 0.3, upper)
    maker.track("USBK_D_N", [(71.24, 10.15), (73.6, 10.15), (73.75, 10.0), (75.0, 10.0)], 0.3, upper)
    # Service, contacts 163 and 165.
    pair(maker, "USBS_D", lower, [(22.7, 13.9), (22.7, 15.95), (75.0, 15.95), (76.0, 16.95), (76.0, 17.4)], "P", w,
         (((22.9, 13.04), (22.9, 13.7)), ((22.5, 13.04), (22.5, 13.7))), (((76.45, 18.1),), ((75.55, 18.1),)))
    # x: via; pin: pad of U4, which the track enters on one side and leaves on the other; out: contact of J5.
    for net, x, pin, out in (("USBS_D_P", 76.45, 76.95, 77.0), ("USBS_D_N", 75.55, 75.05, 75.0)):
        maker.via(net, x, 18.1)
        maker.track(net, [(x, 18.1), (x, 18.5), (pin, 19.1), (pin, 20.66)], 0.3, upper)
        maker.track(net, [(pin, 22.94), (pin, 26.0), (out, 26.1), (out, 27.0)], 0.3, upper)
    # Ground of U4, shut in between the two tracks: a discharge on the connector needs this short way to the planes.
    maker.track("GND", [(76.0, 20.66), (76.0, 19.45)], 0.3, upper)
    maker.via("GND", 76.0, 19.45)
    # Programming, contacts 103 and 105.  A bridge on the upper side passes over the service pair, then the pair follows the left edge, outside the
    # signals of J3.  The bridge also exchanges P and N, as U5 wants them.
    for net, start, x, end in (("USBC_D_P", 34.5, 34.4, 17.8), ("USBC_D_N", 34.9, 35.67, 17.15)):
        maker.track(net, [(start, 13.04), (start, 13.95), (x, 13.95 + abs(x - start)), (x, 14.75)], 0.2, lower)
        maker.via(net, x, 14.75)
        maker.track(net, [(x, 14.75), (x, end)], 0.3, upper)
        maker.via(net, x, end)
    pair(maker, "USBC_D", lower, [(33.6, 17.4), (6.5, 17.4), (6.5, 39.6), (11.7, 39.6), (12.3, 40.2), (12.3, 40.5)], "P", w,
         (((34.4, 17.8), (34.1, 17.65)), ((35.67, 17.15),)), (((12.7, 41.0),), ((11.9, 41.0),)))
    # The same for U5 and J7.  From U5 to J7 the tracks are 0.2 mm wide: the contacts of J7 are 0.5 mm apart.
    for net, x, pin, out in (("USBC_D_P", 12.7, 13.25, 13.05), ("USBC_D_N", 11.9, 11.35, 11.55)):
        maker.via(net, x, 41.0)
        maker.track(net, [(x, 41.0), (pin, 41.55), (pin, 42.96)], 0.3, upper)
        maker.track(net, [(pin, 45.24), (pin, 46.4), (out, 46.6), (out, 48.255)], 0.2, upper)
    # The plug can be turned: each signal has two contacts.  N is joined above the row of contacts and P below it.
    maker.track("USBC_D_N", [(11.55, 47.0), (12.55, 47.0), (12.55, 48.255)], 0.2, upper)
    maker.track("USBC_D_P", [(13.05, 48.255), (13.05, 49.4), (12.05, 49.4), (12.05, 48.255)], 0.2, upper)


def rules(path):
    """Write the stack of the board in its file: the calculation of the impedances reads it.  pcbnew has no function for that."""
    # Name, kind, thickness in mm, permittivity.  1.6 mm in all.  The prepreg of 0.2104 mm sets the widths of the pairs: ask the manufacturer to
    # confirm it before an order (doc/board.md).
    layers = [("F.SilkS", "Top Silk Screen", 0, 0), ("F.Paste", "Top Solder Paste", 0, 0), ("F.Mask", "Top Solder Mask", 0.01524, 3.8), ("F.Cu", "copper", 0.035, 0),
              ("dielectric 1", "prepreg", 0.2104, 4.4), ("In1.Cu", "copper", 0.0152, 0), ("dielectric 2", "core", 1.065, 4.6), ("In2.Cu", "copper", 0.0152, 0),
              ("dielectric 3", "prepreg", 0.2104, 4.4), ("B.Cu", "copper", 0.035, 0), ("B.Mask", "Bottom Solder Mask", 0.01524, 3.8),
              ("B.Paste", "Bottom Solder Paste", 0, 0), ("B.SilkS", "Bottom Silk Screen", 0, 0)]
    lines = []
    for name, kind, thick, er in layers:
        more = f" (thickness {thick})" if thick else ""
        # Above 4 it is a layer of the board itself; the solder mask, at 3.8, has no material to name.
        more += f' (material "FR4") (epsilon_r {er}) (loss_tangent 0.02)' if er > 4 else f" (epsilon_r {er}) (loss_tangent 0)" if er else ""
        lines.append(f'\t\t\t(layer "{name}" (type "{kind}"){more})')
    text = path.read_text(encoding="utf-8")
    stack = "\t\t(stackup\n" + "\n".join(lines) + '\n\t\t\t(copper_finish "ENIG")\n\t\t\t(dielectric_constraints yes)\n\t\t)\n'
    # If a new KiCad writes this line in another way, nothing is replaced and nothing is said: look for "stackup" in the file.
    text = text.replace("\t(setup\n", "\t(setup\n" + stack, 1)
    path.write_text(text, encoding="utf-8")


def main():
    """Build the board and write it."""
    path = pathlib.Path(sys.argv[1]).resolve()
    maker = Maker(path, names_of_open_pins(sys.argv[2]))
    # Both directions: a part without a place, and a place whose part was removed from design.py.
    missing = set(design.PARTS) ^ set(PLACES)
    if missing:
        raise ValueError(f"places and parts differ: {sorted(missing)}")
    maker.outline()
    placed = {ref: maker.place(ref, one) for ref, one in design.PARTS.items()}
    for i, (x, y) in enumerate(HAT_HOLES + MODULE_HOLES):
        maker.hole(f"H{i + 1}", x, y)
    x0, y0, x1, y1 = MODULE                              # the line below stops around the shell of J7
    for a, b in (((6.6, y1), (x0, y1)), ((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (18.0, y1))):
        maker.drawing(a, b, pcbnew.B_SilkS)
    for one in TEXTS:
        maker.text(*one)
    for one in TEXTS_BELOW:
        maker.text(*one, pcbnew.B_SilkS)
    for ref, one in design.PARTS.items():
        if ref.startswith("TP"):
            maker.text(one["value"], PLACES[ref][0], PLACES[ref][1] + 1.75, 0.8, 0) if ref != "TP3" else maker.text(one["value"], 29.3, 50.95, 0.8, 0)
    # After all the other texts, as the names take the room that is left.
    maker.logo(*LOGO)
    maker.name_parts(placed)
    # Places in mm along X.  At J1, the even signals of J3 pass on both sides of the via at 26.9 with no room to spare, and the pair ETH0 passes
    # between those at 32.1 and 35.3: look at ``header_signals`` and ``network_pairs`` before moving one.
    ground_of_module(maker, placed["J1"], (16.1, 19.3, 22.5, 26.9, 32.1, 35.3))
    ground_of_module(maker, placed["J2"], (16.6, 19.17, 22.4, 25.5, 29.5, 31.87, 33.13))
    supply_of_module(maker)
    network_pairs(maker)
    usb_pairs(maker)
    header_signals(maker)
    slow_signals(maker)
    cell_supply(maker)
    # 0.5 mm from the edge: the rules ask for 0.3 mm at least.
    whole = [(0.5, 0.5), (WIDE - 0.5, 0.5), (WIDE - 0.5, HIGH - 0.5), (0.5, HIGH - 0.5)]
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        maker.area("GND", whole, layer)
    pcbnew.ZONE_FILLER(maker.board).Fill(maker.board.Zones())
    pcbnew.SaveBoard(str(path), maker.board, True)       # True: the project file is written by gen_schematic.py, not here
    rules(path)
    print(f"board: {len(placed)} parts placed")


if __name__ == "__main__":
    main()
