# Touchless bin – printed parts

The 18 PETG parts of the **bonded-dock revision**, as code you can view, edit and export for 3D printing.

## This branch: the lid-triangle version

On `main`, a tall mast lifts the cord and the cord hangs down to an anchor on the lid. On this branch (`lid-triangle`), a 40 mm triangle is bonded on the lid instead. The cord runs almost level from a lowered pulley to the triangle's tip. Pulling the tip back opens the lid, and nothing sticks up high behind the bin.

| Part | Change | How it's built |
|---|---|---|
| lid-triangle | new, replaces the lid anchor | parametric code |
| mast | 49 mm shorter | parametric code. `mast(507)` reproduces the Onshape part exactly |
| shroud | cord channel 49 mm shorter | parametric code. `shroud(507)` reproduces the Onshape part exactly |
| pulley, cheek | same shape, 49 mm lower | Onshape STEP, moved down |

The dimensions to play with are at the top of the edits section in `cad.py`:

- `TRIANGLE_HEIGHT` (40): height of the eye above the lid.
- `TRIANGLE_Y` (86): where the eye sits on the lid, 90 mm forward of the hinge, like the old anchor.
- `TRIANGLE_BASE` (45): length of the footprint along the lid.
- `CORD_RISE` (20): how much higher the cord leaves the pulley than the eye.

The pulley height follows from these, and the mast, shroud, pulley and cheek all follow the pulley. Change a number, run `uv run cad.py show`, and they all move together.

Checked on the reference 300 × 300 × 400 mm bin, with the manual's lid weight and balance point (0.45 kg, 150 mm forward of the hinge):

- **Peak cord pull:** 11.2 N, against 10.2 N on `main`. The motor uses about 7 N·cm of its 45.
- **Cord travel to open to 75°:** 96 mm, or 2.4 turns of the bobbin (2.7 on `main`).
- **Clearance:** the triangle stays at least 14 mm from the pulley guard while the lid opens, up to 90°.
- **Gaps:** the pulley group keeps the same gaps as the original.

Check before printing:

- **The glue joint.** The pull now acts 44 mm above the lid, so it tries to peel the triangle's plate off the lid from its front edge. The plate bonds over 21 × 45 mm, against 21 × 26 mm for the old anchor. Peel-test it like the manual says.
- **The clevis.** It now trails backward from the eye instead of standing up from it.

Switch versions with `git switch main` and `git switch lid-triangle`.

```
cad.py         the whole project: load parts, your edits, show, export
step/          the 18 parts exactly as exported from Onshape (never edited)
stl/           generated print files (not in Git, recreate any time)
archive/       everything from before (Onshape exports, manuals, old STLs); not in Git
```

## Everyday commands

Run these in a terminal inside this folder.

```bash
uv run python -m ocp_viewer --port 3939   # 1. start the viewer, then open http://localhost:3939/viewer
uv run cad.py show                        # 2. send every part to the viewer
uv run cad.py show pulley cheek           #    or only some parts
uv run cad.py export                      # 3. write stl/<part>.stl for every part
uv run cad.py export pulley               #    or only one
```

Keep the viewer running in its own terminal tab. Each `show` replaces what's on screen.

## Viewing

The viewer shows parts where they sit in the assembled product, so you see how they fit together.

- **Mouse**: left-drag rotates, right-drag pans, scroll zooms.
- **Tree** (left panel): the eye icon hides or shows a part. Hide the chassis to see inside.
- **Toolbar**: preset views (front, top, iso…) and measuring tools.
- **Clip** tab: slices through the model, the easiest way to check wall thickness and hole fits.

## The framework: build123d

[build123d](https://build123d.readthedocs.io) is a Python CAD library. It uses the same geometry kernel (OpenCascade) as FreeCAD, so its solids are exact B-rep CAD models, not meshes. Units are millimetres.

Instead of clicking features in a GUI, you write what the part is:

```python
from build123d import *

block = Box(40, 20, 10)                     # a 40 × 20 × 10 mm block centred on the origin
hole  = Cylinder(radius=1.65, height=20)    # a Ø3.3 mm pin, 20 mm long, along Z
part  = block - hole                        # subtract it: a block with a through-hole
part  = part + Pos(0, 0, 10) * Box(10, 10, 10)  # add a cube on top, moved up 10 mm
```

The handful of ideas you need:

| Idea | Code | Meaning |
|---|---|---|
| Shapes | `Box`, `Cylinder`, `Sphere`, `Cone` | Basic solids, created centred on the origin |
| Booleans | `a + b`, `a - b`, `a & b` | Join, cut, keep only the overlap |
| Placement | `Pos(x, y, z) * shape`, `Rot(0, 90, 0) * shape` | Move, rotate (degrees) |
| Placement on an axis | `Plane(origin=..., z_dir=...) * shape` | Put a shape's Z axis along any direction |
| Selecting | `part.faces()`, `.edges()`, `.filter_by(GeomType.CYLINDER)`, `.sort_by(Axis.Z)` | Find existing geometry, e.g. "the round faces" or "the top face" |
| Rounding | `fillet(part.edges()..., radius=1)`, `chamfer(...)` | Round or bevel selected edges |
| Measuring | `part.volume`, `part.bounding_box().size`, `face.radius` | Check what you built |

## Editing a part

The STEP files are **solids without history**: the Onshape feature tree didn't come across. You edit them the way a machinist would, by adding and cutting material. That covers most real changes: resizing holes, adding mounting holes, thickening walls, trimming or extending.

Every edit lives in `cad.py`, in the **Your edits** section. Example: the pulley's axle hole is Ø3.3 mm for a Ø3 mm axle. To make it spin more freely, widen it to Ø3.5 mm:

```python
def pulley():
    """Looser axle fit: widen the bore from Ø3.3 to Ø3.5 mm."""
    p = load("pulley")
    bore = min(p.faces().filter_by(GeomType.CYLINDER), key=lambda f: f.radius)  # smallest round face = axle hole
    axis = bore.axis_of_rotation
    return p - Plane(origin=axis.position, z_dir=axis.direction) * Cylinder(radius=3.5 / 2, height=50)

EDITS = {"pulley": pulley}
```

Then `uv run cad.py show pulley` to look at it, and `uv run cad.py export pulley` when it's right. The original in `step/` is never touched, so deleting the line from `EDITS` undoes the edit.

Lesson learned writing this example: `face.center()` is a point *on* a curved face, not on its axis. A cutter placed there lands off-centre. Always look at the result in the viewer and check one number (the new hole diameter, the volume) before printing.

### Working with Claude

Open Claude Code in this folder and describe the change in physical terms:

> "Widen the pulley bore to 3.5 mm."
> "Add two M3 holes 20 mm apart, centred on the back face of the front dock."
> "The battery door is too tight. Shrink its outline by 0.2 mm all round."

Claude edits `cad.py` and checks the result with numbers. You run `show`, look, and ask follow-ups. To learn, ask it to explain any line you don't understand, then try the next small change yourself.

If you'll change a part many times (for example rail lengths for different bins), ask Claude to **rebuild that part parametrically**: code with named dimensions like `length = 182`. The original FeatureScript in `archive/bonded-dock/*.fs` holds the design intent and dimensions. Rebuild only the parts that need it.

## Printing

1. `uv run cad.py export` → `stl/`.
2. Open the STL files in your slicer (PrusaSlicer, OrcaSlicer, Bambu Studio, Cura). Each part is one file, in millimetres.
3. **Orient each part.** The STLs keep the orientation the part has *on the bin*, not the best print orientation. Use the slicer's *Place on face / Lay on face* tool:
   - backplate: flat bonding face on the bed. Keep it flat when removing the brim.
   - receiver: screw-mount face on the bed. No supports in the dovetail tracks.
   - service cover: standing on its lower edge, with a brim.
   - rails (sleeves and sliders): keep supports out of the long bores.
4. Manual's starting profile for PETG: 0.4 mm nozzle, 0.20 mm layers, 4 walls, 5 top/bottom layers, 25 % infill, 220 × 220 mm bed.

The manual (`archive/bonded-dock/Bonded-dock-assembly-manual.pdf`) has the full print and assembly notes.

## Git: saving versions

```bash
git status                       # what changed
git diff                         # the exact changes
git add -A && git commit -m "Widen pulley bore to 3.5 mm"   # save a version
git log --oneline                # history
git restore cad.py               # throw away uncommitted changes
```

Commit after every edit you've checked. Then any experiment can be undone.

## Parts

| Part | Manual name | Print plate | Onshape # |
|---|---|---|---|
| chassis | Revised chassis | 01 | 20 |
| side-sleeve | Side sleeve | 01 | 84 |
| side-slider | Side slider | 01 | 85 |
| front-sleeve | Front sleeve | 01 | 87 |
| front-slider | Front slider | 01 | 88 |
| backplate | Bond-on backplate | 02 | 8 |
| battery-door | Battery door | 02 | 22 |
| service-cover | Service cover | 02 | 21 |
| cheek | Cheek | 02 | 44 |
| pulley | Pulley | 02 | 41 |
| bobbin | Bobbin | 02 | 36 |
| receiver | Screw-on receiver | 03 | 10 |
| mast | Mast | 03 | 38 |
| shroud | Shroud | 03 | 43 |
| pir-pod | PIR pod | 03 | 97 |
| front-dock | Front dock | 03 | 107 |
| pir-adapter | PIR adapter | 03 | 106 |
| lid-triangle | (new on this branch, replaces the lid anchor) | – | – |

## Setting up on another computer

The Python environment lives in `.venv.nosync` so iCloud doesn't try to sync its thousands of files. On a new Mac:

```bash
uv venv .venv.nosync --python 3.13 && ln -sfn .venv.nosync .venv && uv sync
```
