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

EDITS = {}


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
