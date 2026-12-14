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

def along_y(x, z, y0, y1, r):
    """Cylinder along Y from y0 to y1, centred on (x, z)."""
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(r, abs(y1 - y0))


def chassis():
    """Board pilots matched to the lab's M2 and M3 socket-head screws (see README, Screws)."""
    c = load("chassis")
    # Regulator and current monitor: Ø1.9 is too loose to grip an M2 thread; use Ø1.7 like the other M2 pilots.
    for x, z in ((107.5, 291.5), (113.93, 291.5), (140.5, 288.5), (153.3, 288.5)):
        c = c + along_y(x, z, -28.4, -21.3, 0.95) - along_y(x, z, -28.4, -21.3, 0.85)
    # Two pilots were 2.4 mm deep, so the shortest screws (M3x4, M2x4) would bottom out. Go 1 mm deeper,
    # still short of the receiver insert pilots, which start at Y -24.05.
    c -= along_y(94.04, 360.56, -26.0, -25.0, 1.25)  # Uno, 4th hole
    c -= along_y(108.54, 263.99, -26.0, -25.0, 0.85)  # TMC2209 driver, 1 hole
    return c


def along_x(x0, x1, y, z, r):
    """Cylinder along X from x0 to x1, centred on (y, z)."""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def bobbin(core_start=164, hub_r=8, screw_x=161, head_notch=True):
    """Cord drum on the Ø5 motor shaft (axis at Y -48, Z 338). An M3 x 6 socket-head screw grips
    the shaft. Its head stands 0.5 mm off the hub, sits in a notch in the first flange, and turns
    in the free space beside the motor bracket (X 157.3).
    bobbin(162, 7, 159.85, False) is the Onshape original, made for a headless grub screw."""
    y, z, core_end = -48, 338, 170
    drum = (
        along_x(157.95, core_start - 0.4, y, z, hub_r)  # hub
        + along_x(core_start - 1.2, core_start, y, z, 10)  # flange
        + along_x(core_start, core_end, y, z, 6)  # core the cord winds on
        + along_x(core_end, core_end + 1.2, y, z, 10)  # flange
    )
    drum -= along_x(157.4, core_end + 2, y, z, 2.65)  # Ø5.3 bore for the Ø5 shaft
    drum -= along_y(screw_x, z, y + 2, y + hub_r + 1, 1.25)  # Ø2.5 screw hole: tap it M3
    if head_notch:  # only above the cord: below 8.3 mm the flange still keeps the cord on the core
        drum -= along_y(screw_x, z, y + hub_r + 0.3, y + 12, 3.0)
    return drum - along_y(core_start + 1, z + 4, y - 7, y + 7, 0.65)  # cord anchor hole


EDITS = {"chassis": chassis, "bobbin": bobbin}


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
