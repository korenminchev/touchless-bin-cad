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


def rod(start, direction, r, length):
    """Cylinder of radius r from start, length mm along direction."""
    return Plane(start, z_dir=direction) * Pos(0, 0, length / 2) * Cylinder(r, length)


M2_INSERT, M3_INSERT = 1.5, 2.3  # hole radii for the lab's M2 x 4 x 3.2 and M3 x 4 x 5 heat-set inserts


def insert_hole(start, direction, r, through=0):
    """Hole for a 4 mm heat-set insert, 4.5 deep to leave room for the melted plastic.
    through: continue as a Ø3.4 M3 clearance hole to this depth, for a screw that goes on past the insert."""
    hole = rod(start, direction, r, 4.5)
    return hole + rod(start, direction, 1.7, through) if through else hole


def chassis():
    """Heat-set insert holes for every screw (see README, Screws)."""
    c = load("chassis")
    c += Pos(149, -67.25, 377.75) * Box(2, 11.5, 17.5)  # pad on the mast clamp: its 3.85 mm wall is too thin for an insert
    for z in (373, 383):
        c -= insert_hole((148, -65, z), (1, 0, 0), M3_INSERT, through=6)  # the screw goes on into the mast's slot
    for x, z in ((34, 264), (34, 364), (104, 264), (104, 364)):  # receiver, from the back face
        c -= insert_hole((x, -18.5, z), (0, -1, 0), M3_INSERT)
    for x, z in ((41.97, 327.54), (43.24, 375.80), (94.04, 332.62), (94.04, 360.56)):  # Arduino Uno
        c -= insert_hole((x, -28.4, z), (0, 1, 0), M3_INSERT)
    m2_boards = ((108.54, 263.99), (130.13, 263.99), (108.54, 278.59), (130.13, 278.59),  # TMC2209 driver
                 (107.5, 291.5), (113.93, 291.5), (140.5, 288.5), (153.3, 288.5))  # regulator, current monitor
    for x, z in m2_boards:
        c -= insert_hole((x, -28.4, z), (0, 1, 0), M2_INSERT)
    for p in ((23, -56.5, 242.8), (26, -56.5, 383.8), (170, -73.5, 383.8), (170, -73.5, 242.8)):  # service cover
        c -= insert_hole(p, (0, 1, 0), M2_INSERT)
    return c


def along_x(x0, x1, y, z, r):
    """Cylinder along X from x0 to x1, centred on (y, z)."""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(r, x1 - x0)


def bobbin(core_start=164.2, hub_r=9.5, screw_x=161.05, insert=True):
    """Cord drum on the Ø5 motor shaft (axis at Y -48, Z 338). An M3 x 8 socket-head screw in an M3 insert
    grips the shaft. Its head stands about 1 mm off the hub and turns in the free space beside the motor
    bracket (X 157.3). bobbin(162, 7, 159.85, False) is the Onshape original, made for a headless grub screw."""
    y, z, core_end = -48, 338, 170
    drum = (
        along_x(157.95, core_start - 0.4, y, z, hub_r)  # hub
        + along_x(core_start - 1.2, core_start, y, z, 10)  # flange
        + along_x(core_start, core_end, y, z, 6)  # core the cord winds on
        + along_x(core_end, core_end + 1.2, y, z, 10)  # flange
    )
    drum -= along_x(157.4, core_end + 2, y, z, 2.65)  # Ø5.3 bore for the Ø5 shaft
    if insert:
        drum -= insert_hole((screw_x, y + hub_r, z), (0, -1, 0), M3_INSERT, through=hub_r)
        drum -= along_y(screw_x, z, y + hub_r + 0.3, y + 14, 3.0)  # notch in the flange's rim for the screw head
    else:
        drum -= along_y(screw_x, z, y + 2, y + hub_r + 1, 1.25)  # Ø2.5 grub screw hole
    return drum - along_y(core_start + 1, z + 4, y - 7, y + 7, 0.65)  # cord anchor hole


def pir_pod():
    """M2 inserts in the two board posts. The posts grow from Ø4.6 to Ø6 so the insert has 1.5 mm walls."""
    pod, axis = load("pir-pod"), Vector(0, 0.866025, 0.5)  # posts tilt 30 degrees
    for x in (-14, 14):
        tip = Vector(x, 323.448, 360.3) + axis
        pod = pod + rod(tip, axis, 3, 13) - insert_hole(tip, axis, M2_INSERT)
    return pod


def battery_door_boss():
    """The service cover's boss for the battery-door screw (the door itself is the part named battery-door)."""
    return load("service-cover") - insert_hole((78, -56.5, 316), (0, 1, 0), M3_INSERT, through=5)


def rail_sleeve(name, x, y):
    """Lock-screw insert in the sleeve's boss. The screw goes on through the wall and presses the slider."""
    return load(name) - insert_hole((x, y, 353.5), (0, 0, -1), M3_INSERT, through=6)


EDITS = {
    "chassis": chassis,
    "bobbin": bobbin,
    "pir-pod": pir_pod,
    "service-cover": battery_door_boss,
    "side-sleeve": lambda: rail_sleeve("side-sleeve", 157.5, 191),
    "front-sleeve": lambda: rail_sleeve("front-sleeve", 67, 307.5),
}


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
