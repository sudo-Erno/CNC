# CNC Router 300

A parametric CNC router with **300 × 300 × 100 mm travel**, a fixed aluminium gantry, and a moving Y table. This repository contains the mechanical CAD source, component STEP files, a SolidWorks assembly workflow, renders, and gantry stress studies.

![Front perspective of the CNC router, showing the gantry, spindle, and moving table](renders/front.png)

## Design

| Feature | Specification |
| --- | --- |
| Axis travel | X: 300 mm · Y: 300 mm · Z: 100 mm |
| Frame | MISUMI HFS8 aluminium profiles: 4080, 8080, and 80160 |
| Gantry beam | 80 × 160 mm profile, 640 mm long |
| Linear guides | HIWIN HGR20 on X/Y; HGR15 on Z |
| Drive system | SFU1605 ball screws with BK12/BF12 supports |
| Motors | NEMA 23 closed-loop, 2.2 N·m |
| Spindle | 1.5 kW, Ø65 mm, water-cooled, ER11 |
| Table | 380 × 380 × 15 mm aluminium plate with an M6 grid at 50 mm pitch |
| Spoilboard | 380 × 380 × 18 mm MDF, with nine counterbored mounting holes |
| Main carriage plates | 20 mm aluminium X carriage and Z slide plates |

The table moves along Y, the spindle carriage moves along X, and the spindle slide moves along Z. Model dimensions are in millimetres. The coordinate system is X left to right, Y front to back, and Z upward, with the origin at the floor beneath the machine centre.

## Render gallery

| Rear perspective | Side view |
| --- | --- |
| ![Rear perspective showing the gantry structure and drive components](renders/rear.png) | ![Side view showing the gantry and spindle overhang](renders/side.png) |
| **Top view** | **Z-axis detail** |
| ![Top view showing the table and frame layout](renders/top.png) | ![Close-up of the Z slide, spindle clamps, and linear guides](renders/zaxis.png) |

The rendered assembly is also available as [renders/cnc.glb](renders/cnc.glb).

## Repository layout

| Path | Contents |
| --- | --- |
| [src/cnc_router.py](src/cnc_router.py) | Parametric build123d parts, assembly placements, and fasteners |
| [src/export_sw.py](src/export_sw.py) | Exports distinct STEP parts, assembly placements, and the bill of materials |
| [src/check_poses.py](src/check_poses.py) | Checks component overlaps at travel corners or specified poses |
| [src/fea_gantry.py](src/fea_gantry.py) | Simplified gantry model for stiffness and stress studies |
| [renders/](renders/) | Five PNG views, the GLB assembly, and the Blender render script |
| [sw/parts/](sw/parts/) | Exported component STEP files |
| [sw/BOM.csv](sw/BOM.csv) | Bill of materials with quantities and material descriptions |
| [sw/output/placements.csv](sw/output/placements.csv) | Component transforms and subassembly assignments |
| [sw/BuildCNC.bas](sw/BuildCNC.bas) | VBA macro for building native SolidWorks parts and assemblies |
| [studies/](studies/) | X/Y load cases, solver logs, and saved JSON, GLB, and VTU results |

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

The macro creates native parts in `sw/output/parts/` and the `CNC_Frame`, `CNC_Table`, `CNC_XCarriage`, and `CNC_ZSlide` subassemblies under the top-level `CNC_Router_300.SLDASM` in `sw/output/`. Components are fixed in place; float a moving subassembly to add motion mates.

Rerunning the macro replaces assembly files while preserving existing native part files. Updated STEP geometry therefore requires regenerating the corresponding native parts separately.

### Check travel poses

```sh
# Check all eight travel corners.
cad run src/check_poses.py

# Check a specific pose: table_y,carriage_x,z_up in mm.
cad run src/check_poses.py 0,0,50
```

The checker reports component overlaps and allows bounded screw overlap with each screw's intended threaded part. Review its printed overlap count.

### Regenerate renders

After building the assembly, use its returned model ID to refresh the GLB:

```sh
cad model export <cnc_router_id> renders/cnc.glb --tolerance 0.1 --angle 8
cad run renders/render.py
```

The renderer writes all five views at 1920 × 1280 using 64 samples by default. To choose the sample count and views:

```sh
cad run renders/render.py 128 front zaxis
```

Available views are `front`, `rear`, `side`, `top`, and `zaxis`.

## Gantry studies and model assumptions

The [X load case](studies/gantry_x.json) and [Y load case](studies/gantry_y.json) each apply a 200 N force at the spindle tip, with the base side rails fixed, the X carriage centred, and Z fully down. Both specify a 0.05 mm tool-deflection limit and a stress margin of 3. Saved results are in [studies/out_x/](studies/out_x/) and [studies/out_y/](studies/out_y/).

The study bonds guide blocks to rails and omits screws, nuts, and motors. Extrusions are replaced with rectangular tubes matched to catalog bending moments of inertia; their closed sections are stiffer in torsion than the actual slotted profiles. These assumptions limit how closely the results represent the assembled machine.

Component geometry includes catalog-based approximations. The source explicitly marks the BK12 support dimensions as unverified; check supplier drawings before machining mating parts.
