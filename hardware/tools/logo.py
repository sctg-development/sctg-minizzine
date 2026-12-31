"""Reads the logo of SCTG Development, `logo_sctg.svg`, as polygons for the white ink of the board.

Same file as in the repository optimium-keyboard, by the same author.

The file is the original drawing, never changed here.  The board has a single ink: the colours are lost, and the pieces of the same
diamond, which touch each other, become one shape.  Only the orders of SVG found in this drawing are understood; another one is an
error, because a silent gap would print a wrong logo.
"""
import math
import os
import re
import xml.etree.ElementTree

import pcbnew

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_sctg.svg")
# Straight pieces for each curve: at 8 mm wide, the error is below 0.01 mm, ten times finer than the ink.
PIECES = 12


def curve(a, b, c, d):
    """Points of a Bezier curve after its start `a`; `b` and `c` pull it, `d` ends it."""
    out = []
    for k in range(1, PIECES + 1):
        t, u = k / PIECES, 1 - k / PIECES
        out.append(tuple(u ** 3 * p + 3 * u * u * t * q + 3 * u * t * t * r + t ** 3 * s for p, q, r, s in zip(a, b, c, d)))
    return out


def trace(orders):
    """Points of a closed path of SVG.  A small letter counts from the last point, a capital one from the corner of the page."""
    points = []
    for letter, words in re.findall(r"([A-Za-z])([^A-Za-z]*)", orders):
        # "3.77-19.86" and ".5.5" hold two numbers each: SVG leaves out every separator that it can.
        numbers = [float(word) for word in re.findall(r"-?(?:\d+\.?\d*|\.\d+)", words)]
        size = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "Z": 0}.get(letter.upper())
        if size is None or (len(numbers) % size if size else numbers):
            raise ValueError(f"order {letter!r} of the logo is not understood")
        for start in range(0, len(numbers), size or 1):
            # One letter may be followed by several groups of numbers: the order is then repeated for each group.
            some = numbers[start:start + size]
            here = points[-1] if points else (0.0, 0.0)
            ox, oy = here if letter.islower() else (0.0, 0.0)
            if letter.upper() == "H":
                points.append((some[0] + ox, here[1]))
            elif letter.upper() == "V":
                points.append((here[0], some[0] + oy))
            else:
                # In a curve, the three points all count from its start, not from one another.
                pairs = [(x + ox, y + oy) for x, y in zip(some[::2], some[1::2])]
                points += curve(here, *pairs) if letter.upper() == "C" else pairs
    return points


def tile(shape):
    """Points of the square of the middle: rounded corners, then the turn and the shift written in the file."""
    x, y, w, h, r = (float(shape.get(name)) for name in ("x", "y", "width", "height", "rx"))
    dx, dy, angle = map(float, re.fullmatch(r"translate\((\S+) (\S+)\) rotate\((\S+)\)", shape.get("transform")).groups())
    # The y of the page grows downwards, and so does the one of KiCad: the same formula turns the same way in both.
    cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    # Each corner is a quarter of a circle; the straight sides come by themselves between two quarters.
    corners = []
    for cx, cy, first in ((x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180), (x + w - r, y + r, 270)):
        turns = [math.radians(first + 90 * k / PIECES) for k in range(PIECES + 1)]
        corners += [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in turns]
    return [(cos * px - sin * py + dx, sin * px + cos * py + dy) for px, py in corners]


def shapes(left, top, side):
    """The logo as outlines of KiCad, in a square of `side` millimetres whose upper left corner is given."""
    root = xml.etree.ElementTree.parse(SOURCE).getroot()
    page = float(root.get("viewBox").split()[2])
    # The empty shapes ("fill: none") are guides of the designer: the style sheet of the file says which class they have.
    guides = set(re.findall(r"\.([\w-]+)\s*\{\s*fill:\s*none", "".join(root.itertext())))
    # The union is done by KiCad itself, so that the result is a shape that its own rule check accepts.
    whole = pcbnew.SHAPE_POLY_SET()
    for item in root.iter():
        kind = item.tag.split("}")[-1]
        if kind not in ("path", "rect") or item.get("class") in guides:
            continue
        line = pcbnew.SHAPE_LINE_CHAIN()
        for x, y in trace(item.get("d")) if kind == "path" else tile(item):
            line.Append(pcbnew.VECTOR2I_MM(left + x / page * side, top + y / page * side))
        line.SetClosed(True)
        piece = pcbnew.SHAPE_POLY_SET(line)
        # Two neighbours share an exact edge: 2 micrometres more on each side, or a hair of green varnish would divide them.
        piece.Inflate(pcbnew.FromMM(0.002), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, pcbnew.FromMM(0.001))
        whole.BooleanAdd(piece)
    return [whole.UnitSet(k) for k in range(whole.OutlineCount())]
