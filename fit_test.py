"""Fit-test print: check screw holes and sliding fits on your printer before printing the real parts.

    uv run fit_test.py show       see the test plate in the viewer
    uv run fit_test.py export     write stl/fit-test.stl
"""

import sys

from build123d import *  # noqa: F403 - build123d is meant to be star-imported

from cad import HERE, part

HOLES = [2.7, 3.0, 3.3, 3.4, 4.6, 5.3]  # insert holes (3.0 M2, 4.6 M3), screw clearance, the bobbin bore
EXTRA = [0, 0.1, 0.2]  # columns: CAD size, then 0.1 and 0.2 mm bigger
PITCH, LABEL_W, HEAD_H, T = 9, 11, 7, 6  # hole spacing, label column, header row, plate thickness


def engraving(text, x, y):
    """Text cut 0.6 mm into the top of the gauge."""
    return Pos(x, y, T - 0.6) * extrude(Text(text, font_size=3.5), amount=1)


def hole_gauge():
    w, h = LABEL_W + PITCH * len(EXTRA) + 2, HEAD_H + PITCH * len(HOLES) + 2
    g = Pos(w / 2, -h / 2, T / 2) * Box(w, h, T)
    for c, extra in enumerate(EXTRA):
        x = LABEL_W + PITCH * (c + 0.5)
        g -= engraving(f"+{extra:.1f}".replace("0.", "."), x, -HEAD_H / 2)
        for r, d in enumerate(HOLES):
            g -= Pos(x, -(HEAD_H + PITCH * (r + 0.5)), T / 2) * Cylinder((d + extra) / 2, T + 2)
    for r, d in enumerate(HOLES):
        g -= engraving(f"{d}", LABEL_W / 2, -(HEAD_H + PITCH * (r + 0.5)))
    return g


def chunk(name, lo, hi):
    """The real part, cut down to the box between corners lo and hi (assembly coordinates)."""
    lo, hi = Vector(*lo), Vector(*hi)
    return part(name) & Pos((lo + hi) / 2) * Box(*(hi - lo))


def pieces():
    """Each piece is rotated to lie on the bed the way its full part prints."""
    up_is_minus_y, up_is_plus_y = Rot(-90, 0, 0), Rot(90, 0, 0)
    return {
        "hole gauge": hole_gauge(),
        "rail sleeve": chunk("side-sleeve", (100, 140, 300), (200, 165, 400)),
        "rail slider": chunk("side-slider", (100, 140, 300), (200, 165, 400)),
        # chassis prints back face down; the mast prints flat
        "mast clamp": up_is_minus_y * chunk("chassis", (140, -76, 360), (175, -36, 391)),
        "mast": Rot(0, 90, 0) * chunk("mast", (150, -75, 358), (165, -38, 400)),
        # backplate prints bonding face down, receiver prints screw face down
        "dock key": up_is_minus_y * chunk("backplate", (20, -20, 270), (48, 5, 298)),
        "dock socket": up_is_plus_y * chunk("receiver", (0, -20, 268), (50, 5, 300)),
    }


def plate(parts, gap=6, width=170):
    """Lay the pieces out in rows on the bed, each resting on Z = 0."""
    placed, x, y, row = [], 0, 0, 0
    for p in parts:
        b = p.bounding_box()
        if x and x + b.size.X > width:
            x, y, row = 0, y + row + gap, 0
        placed.append(Pos(x - b.min.X, y - b.min.Y, -b.min.Z) * p)
        x, row = x + b.size.X + gap, max(row, b.size.Y)
    return placed


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("show", "export"):
        sys.exit(__doc__)
    named = pieces()
    for name, p in named.items():
        assert p.is_valid and len(p.solids()) == 1, f"{name}: not one valid solid"
    laid = plate(named.values())
    if sys.argv[1] == "show":
        from ocp_viewer import show

        show(*laid, names=list(named))
    else:
        (HERE / "stl").mkdir(exist_ok=True)
        export_stl(Compound(laid), HERE / "stl" / "fit-test.stl")
        print("stl/fit-test.stl")
