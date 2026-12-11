# CNC Router 300 — Budget Prototype

This branch, `prototype/budget-cnc`, explores a lower-cost motion system for the **300 × 300 × 100 mm** CNC router: smooth round-bar guides with plain bushes and M12 threaded-rod drives. The fixed aluminium gantry, moving Y table, motors, spindle, and plate interfaces come from the original design on `main`.

The custom bush housings and shaft clamps are prototype geometry, not catalog replacements. Hardware savings have not been priced; custom-part fabrication may offset them.

![Front perspective of the CNC router, showing the gantry, spindle, and moving table](renders/front.png)

## Design

| Feature | Specification |
| --- | --- |
| Axis travel | X: 300 mm · Y: 300 mm · Z: 100 mm |
| Frame | MISUMI HFS8 aluminium profiles: 4080, 8080, and 80160 |
| Gantry beam | 80 × 160 mm profile, 640 mm long |
| Linear guides | End-supported Ø20 mm shafts on X/Y; Ø16 mm shafts on Z |
| Drive system | M12 × 1.75 threaded rods; two captive nuts per axis; custom 6001 bearing supports |
| Motors | NEMA 23 closed-loop, 2.2 N·m |
| Spindle | 1.5 kW, Ø65 mm, water-cooled, ER11 |
| Table | 380 × 380 × 15 mm aluminium plate with an M6 grid at 50 mm pitch |
| Spoilboard | 380 × 380 × 18 mm MDF, with nine counterbored mounting holes |
| Main carriage plates | 20 mm aluminium X carriage and Z slide plates |

The table moves along Y, the spindle carriage moves along X, and the spindle slide moves along Z. Model dimensions are in millimetres. The coordinate system is X left to right, Y front to back, and Z upward, with the origin at the floor beneath the machine centre.

## Prototype motion system

Smooth shafts guide the axes; threaded rods drive them. Each axis has two shafts and four custom plain-bush carriages. Separate bushes sit inside housings that retain the original plate bolt patterns. The Z shafts move with the spindle plate; the Z bush housings stay on the X carriage.

| Cut component | Quantity | Diameter / thread | Length |
| --- | --- | --- | --- |
| Y guide shaft | 2 | Ø20 mm | 690 mm |
| X guide shaft | 2 | Ø20 mm | 540 mm |
| Z guide shaft | 2 | Ø16 mm | 300 mm |
| Y drive rod | 1 | M12 × 1.75 | 742 mm |
| X drive rod | 1 | M12 × 1.75 | 640 mm |
| Z drive rod | 1 | M12 × 1.75 | 250 mm |

Each drive uses a flange cartridge holding two AF19 hex nuts, with radial retaining screw holes. Both nuts must be phased on the rod during assembly; the design does not claim backlash elimination. Three 6001 bearings per axis provide two bearings at the fixed end and one at the floating end. Covers, washers, and thin jam nuts retain the fixed-end bearings. Couplers have 8 mm motor and 12 mm rod bores.

The [6001 reference dimensions](https://econtent.adhq.com/dam/Original/1035/SKF_6001_Specification_Sheet.pdf) are 12 × 28 × 8 mm. The general round-shaft/plain-bearing arrangement is described in [igus technical information](https://www.igus.co.uk/linear-technology/wiki/technical-information); these custom bushes are not modeled as igus products.

The nominal bush diametral clearance is 0.15 mm. Bush material, retention, press fit, surface finish, alignment, threaded-rod runout, and bearing fits need bench verification. End-supported shafts can flex, and threaded rods introduce friction and backlash; the original stiffness and cutting-load assumptions do not transfer to this branch. No feed rate or machining accuracy has been validated.

The BOM includes loose end-clamp, bearing-cover, and nut-retainer hardware that is not shown as solids. End-clamp anchor details and screw lengths still need resolving against the frame slots or adapter plates. Inherited profile-slot fasteners are also not fully modeled or itemized. This is a mechanical prototype layout, not a completed manufacturing package.

## Render gallery

| Front right perspective | Front left perspective |
| --- | --- |
| ![Front right perspective](renders/front.png) | ![Front left perspective](renders/front_left.png) |
| **Rear left perspective** | **Rear right perspective** |
| ![Rear left perspective](renders/rear.png) | ![Rear right perspective](renders/rear_right.png) |

| Front elevation | Rear elevation |
| --- | --- |
| ![Orthographic front view](renders/front_elevation.png) | ![Orthographic rear view](renders/rear_elevation.png) |
| **Left elevation** | **Right elevation** |
| ![Orthographic left view](renders/left.png) | ![Orthographic right view](renders/right.png) |
| **Top view** | **Bottom view** |
| ![Orthographic top view](renders/top.png) | ![Orthographic underside view with the studio floor hidden](renders/bottom.png) |

| Angled side view | Z-axis detail |
| --- | --- |
| ![Angled side view showing the spindle overhang](renders/side.png) | ![Close-up of the Z slide, spindle clamps, and round guides](renders/zaxis.png) |

The rendered assembly is also available as [renders/cnc.glb](renders/cnc.glb).

## Repository layout

| Path | Contents |
| --- | --- |
| [src/cnc_router.py](src/cnc_router.py) | Parametric build123d parts, assembly placements, and fasteners |
| [src/export_sw.py](src/export_sw.py) | Exports distinct STEP parts, assembly placements, and the bill of materials |
| [src/check_poses.py](src/check_poses.py) | Exact separation/intersection checks, guide end clearance, and checker self-test |
| [src/fea_gantry.py](src/fea_gantry.py) | Legacy HIWIN study, disabled on this branch |
| [renders/](renders/) | Twelve PNG views, the GLB assembly, and the Blender render script |
| [sw/parts/](sw/parts/) | Exported component STEP files |
| [sw/BOM.csv](sw/BOM.csv) | Bill of materials with quantities and material descriptions |
| [sw/output/placements.csv](sw/output/placements.csv) | Component transforms and subassembly assignments |
| [sw/BuildCNC.bas](sw/BuildCNC.bas) | VBA macro for building native SolidWorks parts and assemblies |
| [studies/](studies/) | Historical HIWIN results; not valid for this prototype |

## Working with the model

The Python workflows use the `cad` CLI and its `cad[build123d]` environment. Rendering additionally uses Blender's `bpy` API and `cad.blender`. Run commands from the repository root.

### Build the assembly

```sh
cad run src/cnc_router.py
```

The model exposes three position parameters:

| Parameter | Range | Default |
| --- | --- | --- |
| `table_y` | −150 to +150 mm | 0 mm |
| `carriage_x` | −150 to +150 mm | 0 mm |
| `z_up` | 0 to 100 mm | 50 mm |

Each distinct part has its own `@model` function. Assembly placement data is shared with the SolidWorks exporter so both workflows use the same component positions.

### Export for SolidWorks

The repository already includes STEP files, placements, and a BOM. To regenerate them after changing the design:

```sh
cad run src/export_sw.py
```

To build the native assembly on a Windows machine with SolidWorks:

1. Copy the entire `sw/` folder, including `parts/` and `output/`, to that machine.
2. In **Tools → Options → Import → STEP**, clear **Import multiple bodies as parts**.
3. Select **Tools → Macro → New** and save `BuildCNC.swp` inside the copied `sw/` folder.
4. In the VBA editor, import `BuildCNC.bas`, delete the empty module SolidWorks created, and run `main`.

The macro creates native parts in `sw/output/parts/` and the `CNC_Frame`, `CNC_Table`, `CNC_XCarriage`, and `CNC_ZSlide` subassemblies under the top-level `CNC_Router_Budget_300.SLDASM` in `sw/output/`. Components are fixed in place; float a moving subassembly to add motion mates.

Rerunning the macro replaces assembly files while preserving existing native part files. Updated STEP geometry therefore requires regenerating the corresponding native parts separately.

### Check travel poses

```sh
# Check the nominal pose and all eight travel corners.
cad run src/check_poses.py

# Check a specific pose: table_y,carriage_x,z_up in mm.
cad run src/check_poses.py 0,0,50
```

The checker exits with a failure status for unexpected overlaps and allows bounded mounting-screw overlap only with the named threaded target. It verifies shaft engagement and clearance to the end clamps. The nominal pose and all eight corners passed with no unexpected overlaps; minimum axial housing-to-clamp clearance was 10 mm.

```sh
# Confirm the checker catches deliberately planted collisions.
cad run src/check_poses.py --self-test
```

These checks use nominal thread envelopes, not helical threads. They do not check intermediate poses, loose hardware, structural deflection, wear, backlash, fits, or a manufactured assembly.

### Regenerate renders

After building the assembly, use its returned model ID to refresh the GLB:

```sh
cad model export <cnc_router_id> renders/cnc.glb --tolerance 0.1 --angle 8
cad run renders/render.py
```

The renderer writes all twelve views at 1920 × 1280, with adaptive sampling capped at 64 samples by default. To choose the sample cap and views:

```sh
cad run renders/render.py 128 front zaxis
```

Available perspectives are `front` (front right), `front_left`, `rear` (rear left), and `rear_right`. Orthographic views are `front_elevation`, `rear_elevation`, `left`, `right`, `top`, and `bottom`. The additional views are `side` (angled) and `zaxis` (detail).

All whole-machine views fit the assembly bounds with a margin. The bottom view hides the studio floor and adds lighting beneath the frame. The Z-axis view intentionally crops around the spindle and slide.

To check framing quickly without overwriting the finished images:

```sh
cad run renders/render.py 8 --draft --output-dir /tmp/cnc-render-drafts
```

Drafts are 960 × 640. Final renders can use the same `--output-dir` option to save to another folder.

## Historical gantry studies

The [X load case](studies/gantry_x.json), [Y load case](studies/gantry_y.json), and saved results in [studies/out_x/](studies/out_x/) and [studies/out_y/](studies/out_y/) belong to the original HIWIN design. They bond the guide blocks to their rails and therefore do not represent this prototype's end-supported shafts or sliding bushes.

`src/fea_gantry.py` refuses to build on this branch to prevent reusing those results for the budget variant. Use `main` to reproduce the original study. This branch has no validated stiffness or cutting-load rating.
