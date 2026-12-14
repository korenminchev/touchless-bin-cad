"""The 18 printed parts of the touchless bin (bonded-dock revision).

    uv run cad.py show                  all parts, in their assembled positions
    uv run cad.py show pulley cheek     only these parts
    uv run cad.py export                every part to stl/<name>.stl
    uv run cad.py export pulley         one part
"""

import sys
from pathlib import Path

from build123d import *  # noqa: F403 - build123d is meant to be star-imported

HERE = Path(__file__).parent
PARTS = sorted(p.stem for p in (HERE / "step").glob("*.step"))


def load(name):
    """The part exactly as exported from Onshape."""
    return import_step(HERE / "step" / f"{name}.step")


# ---- Your edits -------------------------------------------------------------
# To change a part, write a function that returns the new shape and add it to
# EDITS. Parts not listed in EDITS are used unchanged. See README for examples.

# Lid-triangle version: the cord lifts the lid from the tip of a short triangle
# bonded on the lid, instead of hanging down from a tall mast. Assembly
# coordinates in mm (X across the bin, Y toward the user, Z up) for the
# reference 300 x 300 x 400 mm bin.

TRIANGLE_HEIGHT = 40  # eye centre above the lid
TRIANGLE_Y = 86  # eye position: 90 mm forward of the hinge, like the old lid anchor
TRIANGLE_BASE = 45  # footprint length along the lid; longer spreads the bond load
CORD_RISE = 20  # cord leaves the pulley this much higher than the eye; more = less pull

LID_TOP, LID_EDGE = 408, 153  # closed lid's top surface and its outer side edge
CORD_X = 166  # the cord runs in this vertical plane, 16 mm outside the bin wall
PULLEY_Y, GROOVE_R = -47, 10.4  # pulley axle; groove radius plus half the cord
ORIGINAL_PULLEY_Z = 507
PULLEY_Z = LID_TOP + TRIANGLE_HEIGHT + CORD_RISE - GROOVE_R


def block(a, b, round_axis=None, r=0):
    """Box between corners a and b, its edges along round_axis rounded to r."""
    a, b = Vector(*a), Vector(*b)
    box = Pos((a + b) / 2) * Box(*(b - a))
    return fillet(box.edges().filter_by(round_axis), r) if r else box


def rod_x(x0, x1, y, z, r):
    """Cylinder along X from x0 to x1, centred on (y, z)."""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def mast(pz=PULLEY_Z):
    """6 x 10 mm post in the chassis clamp, with an arm holding the pulley axle at height pz."""
    x, y = CORD_X - 12, PULLEY_Y - 23
    post = block((x, y, 360), (x + 6, y + 10, pz - 18), Axis.Z, 2)  # bottom sits in the chassis clamp
    slot = block((x - 1, y + 3, 370), (x + 7, y + 7, 405), Axis.X, 1.9)  # clamp screws: 35 mm of height adjustment
    arm = block((x, y, pz - 20), (x + 4, PULLEY_Y + 5, pz + 9))
    bore = rod_x(x - 1, x + 5, PULLEY_Y, pz, 1.6)  # Ø3.2 for the Ø3 axle
    return post - slot + (arm - bore)


def shroud(pz=PULLEY_Z):
    """Guard around the pulley at height pz, plus the channel guarding the cord up from the bobbin."""
    x, y = CORD_X, PULLEY_Y
    guard = rod_x(x - 7, x + 7, y, pz, 16) - rod_x(x - 4.5, x + 4.5, y, pz, 13.5) - rod_x(x - 8, x + 8, y, pz, 1.8)
    guard -= block((x - 1.5, y - 17, pz - 17), (x + 1.5, y + 17, pz + 17))  # 3 mm slot all round for the cord
    channel = block((x - 5, y - 17, 390), (x + 5, y - 4, pz - 13), Axis.Z, 2)  # starts on the chassis top (Z 390)
    channel -= block((x - 2, y - 13, 388), (x + 2, y - 7, pz - 11))
    return guard + channel - block((x + 4.3, y - 18, pz - 17), (x + 8, y + 18, pz + 18))  # open side: the cheek closes it


def lid_triangle(height=TRIANGLE_HEIGHT):
    """Bonds on the lid like the old anchor; the same clevis and pin fit its eye."""
    eye_z = LID_TOP + height
    rear, front = TRIANGLE_Y - 4.2, TRIANGLE_Y - 4.2 + TRIANGLE_BASE
    # 21 mm of the plate bonds to the lid; the rest reaches out past the lid edge to the cord plane.
    plate = block((LID_EDGE - 21, rear, LID_TOP), (CORD_X + 3, front, LID_TOP + 5), Axis.Z, 3)
    outline = Polygon((rear, LID_TOP), (front, LID_TOP), (TRIANGLE_Y, eye_z), align=None)
    web = extrude(Plane.YZ.offset(CORD_X - 3) * outline, amount=6)
    eye = rod_x(CORD_X - 3, CORD_X + 3, TRIANGLE_Y, eye_z, 4.2)
    return plate + web + eye - rod_x(CORD_X - 4, CORD_X + 4, TRIANGLE_Y, eye_z, 1.8)  # Ø3.6 eye


def lowered(name):
    """A pulley-group part unchanged in shape, moved down with the pulley."""
    return Pos(0, 0, PULLEY_Z - ORIGINAL_PULLEY_Z) * load(name)


EDITS = {
    "mast": mast,
    "shroud": shroud,
    "pulley": lambda: lowered("pulley"),
    "cheek": lambda: lowered("cheek"),
    "lid-triangle": lid_triangle,
}
# The lid triangle replaces the lid anchor.
PARTS = sorted(set(PARTS) - {"lid-anchor"} | set(EDITS))


def part(name):
    return EDITS[name]() if name in EDITS else load(name)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("show", "export"):
        sys.exit(__doc__)
    cmd, names = sys.argv[1], sys.argv[2:] or PARTS
    unknown = set(names) - set(PARTS)
    if unknown:
        sys.exit(f"Unknown part(s): {', '.join(unknown)}\nParts: {', '.join(PARTS)}")

    shapes = [part(n) for n in names]
    if cmd == "show":
        from ocp_viewer import show

        show(*shapes, names=names)
    else:
        (HERE / "stl").mkdir(exist_ok=True)
        for name, shape in zip(names, shapes):
            # An edit can leave broken geometry or split a part in two; never print that.
            assert shape.is_valid and len(shape.solids()) == 1, f"{name}: not one valid solid"
            export_stl(shape, HERE / "stl" / f"{name}.stl")
            print(f"stl/{name}.stl")
