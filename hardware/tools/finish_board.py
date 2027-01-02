# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Finishes the board after the router: ground vias, copper areas, stable identifiers.

    <python of KiCad> finish_board.py <routed.kicad_pcb> <final.kicad_pcb>

The upper and lower ground areas are cut in pieces by the tracks.  Each piece needs its own way to the ground planes, and the returns of the
fast pairs need one near each change of side.  So vias are spread over the free copper, then added in every piece that has none.
"""
import math
import pathlib
import re
import sys
import uuid

import pcbnew

# KiCad counts in nanometres, hence the divisions by 1e6 of this file: everything here is in mm.  The vias are those of the whole board, 0.6 mm with a
# hole of 0.3 mm: 0.3 below is their radius.
STEP = 0.5                                               # mm, grid of the places that are tried
SPREAD = 4.0                                             # mm between two vias of the first pass
KEEP = 0.3 + 0.2                                         # radius of the via and clearance
CLOSE = 0.3 + 0.165                                      # the same for a piece of ground that has no other place; the rule of the board is 0.16
# From the edge of the board to the centre of a via: its radius, the 0.3 mm of the rule between copper and edge, and a margin of 0.2 mm.
EDGE = 0.8


def distance(px, py, ax, ay, bx, by):
    """Distance from a point to a segment."""
    dx, dy = bx - ax, by - ay
    long = dx * dx + dy * dy
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / long)) if long else 0
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


class Free:
    """Answers whether a ground via may stand at a point."""

    def __init__(self, board):
        """Read every obstacle once: asking KiCad for each point of the grid would take minutes."""
        self.board = board
        self.segments, self.boxes, self.circles = [], [], []
        for item in board.GetTracks():
            if item.Type() == pcbnew.PCB_VIA_T:
                p = item.GetPosition()
                self.circles.append((p.x / 1e6, p.y / 1e6, 0.3 + 0.25))       # copper of two vias 0.25 mm apart, also on the same net
            else:
                a, b = item.GetStart(), item.GetEnd()
                # A track of ground is no obstacle for the copper, but the via would eat a narrow one.
                self.segments.append((a.x / 1e6, a.y / 1e6, b.x / 1e6, b.y / 1e6, item.GetWidth() / 2e6))
        for pad in board.GetPads():
            box = pad.GetBoundingBox()                    # never a via in a pad, ground included: the solder would flow away
            self.boxes.append((box.GetLeft() / 1e6, box.GetTop() / 1e6, box.GetRight() / 1e6, box.GetBottom() / 1e6))
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                p = pad.GetPosition()
                self.circles.append((p.x / 1e6, p.y / 1e6, 2.6))              # head of the screw
        # The logo is the only filled drawing of the ink: a hole would show in it.
        for item in board.GetDrawings():
            if item.GetLayer() == pcbnew.F_SilkS and item.Type() == pcbnew.PCB_SHAPE_T and item.GetShape() == pcbnew.SHAPE_T_POLY:
                box = item.GetBoundingBox()
                self.boxes.append((box.GetLeft() / 1e6, box.GetTop() / 1e6, box.GetRight() / 1e6, box.GetBottom() / 1e6))
        # The 5 V areas of the outer layers.  Those of the inner layers do not count: KiCad opens them around a via of another net.
        self.areas = [z for z in board.Zones() if z.GetNetname() != "GND" and z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu)]
        limits = board.GetBoardEdgesBoundingBox()
        self.limits = (limits.GetLeft() / 1e6 + EDGE, limits.GetTop() / 1e6 + EDGE, limits.GetRight() / 1e6 - EDGE, limits.GetBottom() / 1e6 - EDGE)

    def at(self, x, y, keep=KEEP):
        """True when a via of 0.6 mm fits at this place.

        ``keep``: distance from its centre to the copper of others, ``KEEP`` or, for a piece that has no other place, ``CLOSE``.
        """
        x0, y0, x1, y1 = self.limits
        if not (x0 <= x <= x1 and y0 <= y <= y1):
            return False
        # The corners are round: there, the edge is nearer than the rectangle says.  The radius used here is 3.5 mm (EDGE + 2.7), a little more than
        # the 3 mm of the board: it only refuses a few more places.
        in_x, in_y = max(x0 + 2.7 - x, 0, x - x1 + 2.7), max(y0 + 2.7 - y, 0, y - y1 + 2.7)
        if in_x and in_y and math.hypot(in_x, in_y) > 2.7:
            return False
        if any(math.hypot(x - cx, y - cy) < r + 0.3 for cx, cy, r in self.circles):
            return False
        if any(distance(x, y, *s[:4]) < s[4] + keep for s in self.segments):
            return False
        if any(math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3])) < keep for b in self.boxes):
            return False
        # Last, because KiCad is asked for each point: most of the places are already refused above.
        point = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
        return not any(z.Outline().Collide(point, pcbnew.FromMM(keep)) for z in self.areas)

    def add(self, net, x, y):
        """Put the via, which becomes an obstacle for the next ones."""
        via = pcbnew.PCB_VIA(self.board)
        via.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        via.SetWidth(pcbnew.FromMM(0.6))
        via.SetDrill(pcbnew.FromMM(0.3))
        via.SetNet(net)
        self.board.Add(via)
        self.circles.append((x, y, 0.3 + 0.25))


def vias_in_pads(board):
    """List the vias whose hole opens in a pad to solder, as texts.  KiCad has no rule for it when both have the same net.

    The solder would flow through the hole and leave the part badly held.  The test points are not soldered: a via does them no harm.
    """
    found = []
    pads = [p for p in board.GetPads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and not p.GetParentFootprint().GetReference().startswith("TP")]
    for via in board.GetTracks():
        if via.Type() != pcbnew.PCB_VIA_T:
            continue
        hole = pcbnew.SHAPE_CIRCLE(via.GetPosition(), via.GetDrillValue() // 2)
        for pad in pads:
            if pad.GetEffectiveShape(pcbnew.B_Cu if pad.IsOnLayer(pcbnew.B_Cu) else pcbnew.F_Cu).Collide(hole, 0):
                found.append(f"{pad.GetParentFootprint().GetReference()} pad {pad.GetNumber()} ({via.GetNetname()})")
    return found


def pieces_without_ground(board):
    """Pieces of the outer ground areas that touch neither a via nor a drilled pad of the ground.

    The inner layers are not examined: every ground via crosses them.  The areas must be filled before the call.
    """
    drilled = [v.GetPosition() for v in board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == "GND"]
    # A drilled pad of the ground crosses the inner planes, so it is as good as a via.  A surface pad is not: it leaves its piece alone.
    drilled += [p.GetPosition() for p in board.GetPads() if p.GetNetname() == "GND" and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    for zone in board.Zones():
        if zone.GetNetname() == "GND" and zone.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu):
            filled = zone.GetFilledPolysList(zone.GetLayer())
            for i in range(filled.OutlineCount()):
                piece = pcbnew.SHAPE_POLY_SET(filled.UnitSet(i))
                # The test is made around the centre, as the copper of an area may stop at the ring of a drilled pad.  0.9 mm passes the ring of the
                # 40-pin connector (1.7 mm wide, so 0.85 mm).  For a larger pad the piece may be listed for nothing: it only receives one more via.
                if not any(piece.Collide(p, pcbnew.FromMM(0.9)) for p in drilled):
                    yield piece


def place_inside(free, piece):
    """Place of a via in a small piece of ground: a fine grid, from the middle to the outside.  ``None`` when nothing fits."""
    box = piece.BBox()
    x0, y0, x1, y1 = (v / 1e6 for v in (box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom()))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    points = [(round(x0 + 0.1 * i, 3), round(y0 + 0.1 * j, 3)) for i in range(int((x1 - x0) / 0.1) + 1) for j in range(int((y1 - y0) / 0.1) + 1)]
    for x, y in sorted(points, key=lambda p: math.hypot(p[0] - cx, p[1] - cy)):
        if piece.Contains(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))) and free.at(x, y, CLOSE):
            return x, y
    return None


def steady_identifiers(path):
    """Number the objects of the board in the order of the file.

    The router gives random identifiers: without this, two identical boards would differ on every line, and a review could not see a real change.
    Only the identifiers of the board change; those of the schematic, which link both files, are elsewhere ("path") and stay.
    """
    text = path.read_text(encoding="utf-8")
    known = {}
    for old in re.findall(r'\(uuid "([0-9a-f-]{36})"\)', text):
        known.setdefault(old, str(uuid.uuid5(uuid.NAMESPACE_URL, f"minizzine/{len(known)}")))
    path.write_text(re.sub(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", lambda m: known.get(m[0], m[0]), text), encoding="utf-8")


def identifiers_from_content(path):
    """Give each track and via of the router an identifier that comes from its place, instead of a random one.

    KiCad writes them in the order of their identifiers: without this, the same tracks come in another order at each run.
    """
    def block(match):
        """One track: the same text always gives the same identifier."""
        text = match.group(0)
        bare = re.sub(r'\(uuid "[^"]*"\)', "", text)
        return re.sub(r'\(uuid "[^"]*"\)', lambda _: f'(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, bare)}")', text)
    text = path.read_text(encoding="utf-8")
    path.write_text(re.sub(r"^\t\((?:segment|via|arc)\n(?:\t\t.*\n)+\t\)$", block, text, flags=re.M), encoding="utf-8")


def main():
    """Read the board of the router, finish it and write it under another name: the board of each step stays there for a comparison."""
    # Fixed, so that two runs give the same file.  It differs from the seed of gen_board.py: the same series could give a new via an identifier that
    # an object of the board already has.
    pcbnew.KIID.SeedGenerator(20270101)
    identifiers_from_content(pathlib.Path(sys.argv[1]))
    board = pcbnew.LoadBoard(sys.argv[1])
    net = board.FindNet("GND")
    free = Free(board)
    x0, y0, x1, y1 = free.limits
    grid = [(round(x0 + i * STEP, 3), round(y0 + j * STEP, 3)) for j in range(int((y1 - y0) / STEP) + 1) for i in range(int((x1 - x0) / STEP) + 1)]
    # Sorted out before any via is added: ``add`` changes the obstacles, and the spacing of the next loop is larger than what they would forbid.
    grid = [p for p in grid if free.at(*p)]
    done = []
    for x, y in grid:
        if all(math.hypot(x - a, y - b) >= SPREAD for a, b in done):
            free.add(net, x, y)
            done.append((x, y))
    # The pieces only exist once the areas are filled, with the vias of the first pass in place.
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    # A new via can cut a narrow piece in two, hence more than one turn.  KiCad removes the pieces that touch nothing: those that are found here
    # hold a surface pad of the ground, which would have no short way to the planes.
    for _ in range(3):
        # Emptied at each turn: only what stays after the last one is reported.
        alone = []
        for piece in list(pieces_without_ground(board)):
            place = place_inside(free, piece)
            if place:
                free.add(net, *place)
                done.append(place)
            else:
                box = piece.BBox()
                alone.append((round(box.GetCenter().x / 1e6, 1), round(box.GetCenter().y / 1e6, 1)))
        filler.Fill(board.Zones())
    # True: the project file beside the board holds the rules of the manufacturer and must not be replaced.
    pcbnew.SaveBoard(sys.argv[2], board, True)
    steady_identifiers(pathlib.Path(sys.argv[2]))
    wrong = vias_in_pads(board)
    if wrong:
        # The chain stops here, before the board of the repository is replaced.
        sys.exit(f"via in a pad: {wrong}")
    print(f"finish: {len(done)} ground vias, pieces of ground without room for a via: {alone}")


if __name__ == "__main__":
    main()
