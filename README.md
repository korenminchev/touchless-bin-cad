# Touchless bin – printed parts

The 18 PETG parts of the **bonded-dock revision**, as code you can view, edit and export for 3D printing.

```
cad.py         the whole project: load parts, your edits, show, export
step/          the 18 parts exactly as exported from Onshape (never edited)
stl/           print files exported from the code (re-export and commit them after every edit)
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

## Screws

Every screw below is a socket-head cap screw (DIN 912) from the lab's screw box. Each length was checked against the depth of its hole in the CAD.

| Where | Qty | Screw | Goes into |
|---|---|---|---|
| Receiver to chassis | 4 | M3 × 8 | heat-set inserts in the chassis; reaches 4.8 mm into the 5 mm insert. The heads stay 8 mm clear of the backplate along the whole slide |
| Bobbin on the motor shaft | 1 | M3 × 6 | Ø2.5 hole in the hub (tap it M3). The tip grips the shaft; the head sits in a notch in the flange and turns 0.95 mm clear of the motor bracket |
| Motor to its bracket | 4 | M3 × 6 | the motor's own threads, 3.2 mm deep. Reach them with a 2.5 mm hex key through the side ports |
| Mast clamp | 2 | M3 × 8 | Ø2.7 holes; the tip passes on into the mast's slot |
| Rail locks | 2 | M3 × 8 | Ø2.5 holes (tap them M3); the tip presses on the slider. It has no nylon tip, so tighten gently |
| Battery door | 1 | M3 × 8 | Ø2.5 hole in the service cover; stops 0.2 mm short of the bottom |
| Service cover | 4 | M2 × 8 | Ø1.7 holes |
| Arduino Uno | 3 + 1 | M3 × 8, and M3 × 4 in the one shallow post | Ø2.5 holes |
| TMC2209 driver | 3 + 1 | M2 × 8, and M2 × 4 in the one shallow post | Ø1.7 holes |
| 5 V regulator, current monitor | 2 + 2 | M2 × 8 | Ø1.7 holes |
| PIR sensor | 2 | M2 × 8 | Ø1.7 holes in the pod |

To fit these screws, `cad.py` changes two parts:

- **Chassis:**
  - The regulator and current-monitor holes are now Ø1.7 instead of Ø1.9. A Ø1.9 hole barely grips an M2 thread.
  - The two shallow posts (one Uno hole, one driver hole) are now 3.4 mm deep instead of 2.4. Otherwise the shortest screws in the box (M3 × 4, M2 × 4) would hit the bottom before tightening.
- **Bobbin:** rebuilt as parametric code, because the original needed a headless grub screw, which the box doesn't have. `bobbin(162, 7, 159.85, False)` reproduces the Onshape part exactly.
  - The hub is thicker (Ø16), so an M3 × 6 bites 5.4 mm of plastic before reaching the shaft.
  - The screw sits 1.15 mm further from the motor.
  - The near flange has a notch for the screw head, but only above the cord, so it still keeps the cord on the drum.
  - The cord drum is 6 mm wide instead of 8, room for 6.7 turns of cord; the design needs about 4.
  - When fitting it, turn the bobbin by hand once before closing up: the screw head must not touch the bracket.

Not in the box:

- **Dock lock pin:** a Ø4 pin with a spring ball. An M4 × 22 from the box fits the holes as a plain drop-in pin, but nothing holds it in except gravity.
- **Pulley axle:** a smooth Ø3 × 28 mm rod. An M3 × 30 with an M3 nut can stand in, since the holes already fit it, but the pulley then turns on the screw's thread.
- **Heat-set inserts:** four M3 × 5 mm, for the receiver screws.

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
| lid-anchor | Lid anchor | 03 | 45 |

## Setting up on another computer

The Python environment lives in `.venv.nosync` so iCloud doesn't try to sync its thousands of files. On a new Mac:

```bash
uv venv .venv.nosync --python 3.13 && ln -sfn .venv.nosync .venv && uv sync
```
