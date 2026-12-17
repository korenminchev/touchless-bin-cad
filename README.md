# Touchless bin – printed parts

The 18 PETG parts of the **bonded-dock revision**, as code you can view, edit and export for 3D printing.

```
cad.py         the whole project: load parts, your edits, show, export
fit_test.py    a test print for screw holes and sliding fits (print it first)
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

## Fit test (print this first)

Printers make holes a little small and outer walls a little big. Before the long prints, print one plate that checks every insert hole, screw hole and sliding fit in the design:

```bash
uv run fit_test.py show      # look at it
uv run fit_test.py export    # → stl/fit-test.stl
```

It contains:

| Piece | What it tests | Gap in CAD |
|---|---|---|
| hole gauge | every hole size in the design (rows), at CAD size, +0.1 and +0.2 mm (columns) | – |
| rail sleeve + rail slider | 25 mm of the real side rail | 0.30 mm |
| mast clamp + mast | the real chassis clamp and mast section | **0.15 mm (tightest fit)** |
| dock key + dock socket | one real dovetail from the backplate and receiver | 0.30 mm |

The real-part pieces are cut from the parts as `cad.py` builds them, so the mast clamp piece has its new insert pad. They lie in the same orientation their full parts print in.

**Printing it:** same PETG profile as below. Add a brim (the mast clamp is a tall, thin wall) and keep supports out of the gauge holes, rail bore and dovetail track.

**Reading the hole gauge.** In each row, find the column where the hardware fits the way it should:

| Row | Hardware | Good fit |
|---|---|---|
| 2.7 | M2 screw (service cover) | drops through freely |
| 3.0 | M2 heat-set insert | sits in the mouth without falling in, and the iron presses it in without bulging the wall |
| 3.3 | M3 screw | drops through freely |
| 3.4 | M3 screw past an insert | turns freely |
| 4.6 | M3 heat-set insert, Ø4 lock pin | insert: as for 3.0. Pin: slides through freely, little wobble |
| 5.3 | Ø5 motor shaft | slides on, the bobbin's set screw does the holding |

- **Every row is best at +0.1 (or +0.2):** your printer makes holes small. In Bambu Studio set *Process → Quality → X-Y hole compensation* to **half** that value (0.05 or 0.1). It moves each wall, so the diameter grows by twice the setting. Re-print the gauge to confirm.
- **Only one or two rows are off:** ask Claude to change just those holes in `cad.py`.
- The gauge holes print vertically. A hole lying sideways in a real part sags at the top and prints a bit smaller, so drill those to size.

**The sliding pairs:**

- **Rail:** the slider should slide through the sleeve by hand with no binding and little play.
- **Mast:** it should slide into the clamp. If it binds, ask Claude to make the mast 0.15 mm thinner. That gives it 0.3 mm like the other fits, and the mast is cheaper to reprint than the chassis.
- **Dock:** set the key into the open end of the socket and slide it to the stop. It must not pull straight off. Slid back, it must lift out freely.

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

Every screw is a socket-head cap screw (DIN 912) from the lab's screw box. All of them except the motor's go into brass heat-set inserts from the lab's insert kit:

- **M2:** M2 × 4 × 3.2 inserts (4 mm long, Ø3.2) in Ø3.0 holes.
- **M3:** M3 × 4 × 5 inserts (4 mm long, Ø5) in Ø4.6 holes.

Every insert hole is 4.5 mm deep: the insert plus 0.5 mm for the plastic it pushes ahead of it. One insert length per size fits every spot, so they can't be mixed up. The 5 mm inserts don't fit the bobbin hub, and the kit's M3 inserts with a Ø4.2 body need a smaller hole than Ø4.6.

| Where | Qty | Screw | Insert sits in | Notes |
|---|---|---|---|---|
| Receiver to chassis | 4 | M3 × 8 | chassis back face | The tip ends 4.8 mm down, in the old Ø4.0 hole under the insert. The heads stay 8 mm clear of the backplate along the whole slide |
| Arduino Uno | 4 | M3 × 5 | chassis posts | |
| TMC2209 driver | 4 | M2 × 5 | chassis posts | |
| 5 V regulator, current monitor | 2 + 2 | M2 × 5 | chassis posts | |
| Service cover | 4 | M2 × 6 | chassis | |
| Mast clamp | 2 | M3 × 10 | new pad on the clamp | The tip goes on into the mast's slot, as before |
| Rail locks | 2 | M3 × 8 | sleeve bosses | The screw goes on through and presses the slider. It has no nylon tip, so tighten gently |
| Battery door | 1 | M3 × 8 | service-cover boss | |
| PIR sensor | 2 | M2 × 5 | pod posts | |
| Bobbin on the motor shaft | 1 | M3 × 8 | hub | Works as a set screw: the tip presses the shaft and the head stands about 1 mm off the hub, 1 mm clear of the motor bracket as it turns |
| Motor to its bracket | 4 | M3 × 6 | none | The motor's own threads, 3.2 mm deep. Reach them with a 2.5 mm hex key through the side ports |

In all: 14 M2 inserts, 14 M3 inserts, and screws M2 × 5 (10), M2 × 6 (4), M3 × 5 (4), M3 × 6 (4), M3 × 8 (8), M3 × 10 (2).

The board screws assume 1.6 mm thick boards. Then a × 5 screw ends 3.4 mm down, inside the insert. A longer one would hit the bottom of the hole.

Press each insert in from the face the screw comes from, until it is flush.

To fit the inserts, `cad.py` changes six parts:

- **Chassis:** every screw hole is now an insert hole. The mast clamp's wall was only 3.85 mm thick, so it gets a 2 mm pad on the outside for the inserts.
- **PIR pod:** the two board posts grow from Ø4.6 to Ø6, so the insert has 1.5 mm walls. Check that they clear the parts on the back of the PIR board.
- **Service cover:** the battery-door boss.
- **Side and front sleeves:** the rail-lock bosses.
- **Bobbin:** rebuilt as parametric code, because the original needed a headless grub screw, which the box doesn't have. `bobbin(162, 7, 159.85, False)` reproduces the Onshape part exactly.
  - The hub is Ø19, so an M3 insert fits in it, aimed at the shaft.
  - The screw sits 1.2 mm further from the motor, so the head clears the bracket.
  - The near flange has a small notch in its rim for the screw head.
  - The cord drum is 5.8 mm wide instead of 8, room for 6.4 turns of cord; the design needs about 4.
  - When fitting it, turn the bobbin by hand once before closing up: the screw head must not touch the bracket.

Two spots have only 0.8 mm of plastic around the insert: the Arduino Uno posts, and the bobbin hub on the motor side. Press those slowly with the iron and stop if the wall bulges. Making the Uno posts wider would first need checking against the solder joints under the Uno, so they keep their original size.

Not in the box:

- **Dock lock pin:** a Ø4 pin with a spring ball. An M4 × 22 from the box fits the holes as a plain drop-in pin, but nothing holds it in except gravity.
- **Pulley axle:** a smooth Ø3 × 28 mm rod. An M3 × 30 with an M3 nut can stand in, since the holes already fit it, but the pulley then turns on the screw's thread.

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
