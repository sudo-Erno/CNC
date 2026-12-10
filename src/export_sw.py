# /// script
# dependencies = ["cad[build123d]"]
# ///
"""Export the CNC router for SolidWorks.

Writes, next to sw/BuildCNC.bas:
  sw/parts/<Part>.STEP          one STEP per distinct part
  sw/output/placements.csv      sub-assembly / instance / component / transform / material
  sw/BOM.csv                    part, quantity, description, material

Run:  cad run src/export_sw.py
Then in SolidWorks run sw/BuildCNC.bas (see the header of that file).

Transform format is SolidWorks MathTransform.ArrayData: r0..r2 image of X,
r3..r5 image of Y, r6..r8 image of Z, translation in mm (the macro converts to m).
Placements are at the nominal pose (table_y, carriage_x, z_up defaults).
"""
import csv
from collections import Counter
from pathlib import Path

import cnc_router as m

ROOT = Path(__file__).resolve().parent.parent / "sw"
TOP = "CNC_Router_300"

# sub-assembly per instance name prefix; first match wins, the rest go to the frame
GROUPS = [
    ("CNC_ZSlide", ("Z_Rail", "Z_Plate", "Z_NutBlock", "Z_Nut", "Z_SpindleClamp", "Z_Spindle")),
    ("CNC_XCarriage", ("X_Carriage", "X_CarriagePlate", "X_NutBlock", "X_Nut", "Z_")),
    ("CNC_Table", ("Y_Carriage", "Y_Table", "Y_NutBlock", "Y_Nut", "Y_Spoilboard")),
]
FRAME = "CNC_Frame"
SUBS = [FRAME, "CNC_Table", "CNC_XCarriage", "CNC_ZSlide"]

AL = "6061-T6 (SS)"
STEEL = "Plain Carbon Steel"
INFO = {   # part -> (description, SolidWorks material or "" for purchased assemblies)
    "Profile_4080_L750": ("MISUMI HFS8-4080-750 (base sides, Y rail beams)", AL),
    "Profile_4080_L560": ("MISUMI HFS8-4080-560 (base cross members)", AL),
    "Profile_8080_L235": ("MISUMI HFS8-8080-235 (gantry uprights)", AL),
    "Profile_80160_L640": ("MISUMI HFS8-80160-640 (gantry beam)", AL),
    "GantrySidePlate_12": ("6061 plate 12 mm, 160x475, gantry side", AL),
    "HGR20_L690": ("HIWIN HGR20 rail L690 (Y)", STEEL),
    "HGR20_L540": ("HIWIN HGR20 rail L540 (X)", STEEL),
    "HGR15_L300": ("HIWIN HGR15 rail L300 (Z)", STEEL),
    "HGW20CC": ("HIWIN HGW20CC flanged block (Y)", STEEL),
    "HGH20CA": ("HIWIN HGH20CA block (X)", STEEL),
    "HGH15CA": ("HIWIN HGH15CA block (Z)", STEEL),
    "SFU1605_Y": ("Ball screw SFU1605 (TBI SFU01605-4), BK12/BF12 ends (Y)", STEEL),
    "SFU1605_X": ("Ball screw SFU1605 C7, BK12/BF12 ends (X)", STEEL),
    "SFU1605_Z": ("Ball screw SFU1605 C7, BK12/BF12 ends (Z)", STEEL),
    "SFU1605_Nut": ("TBI SFU01605-4 ball nut, flange D48 flats 40, L45", STEEL),
    "BK12": ("BK12 fixed-side support unit (dims NOT verified)", STEEL),
    "BF12": ("BF12 floating-side support unit", STEEL),
    "SupportSpacer": ("6061 plate 10 mm, 40x100, BF12 spacer", AL),
    "MotorBracket": ("6061 machined L bracket, BK12 + NEMA23", AL),
    "JawCoupler_8x10": ("Jaw coupler D25 L30, 8 mm x 10 mm", ""),
    "NEMA23_CL": ("NEMA23 closed-loop 2.2 Nm, 8 mm shaft + CL57T driver", ""),
    "TablePlate": ("6061 plate 15 mm, 380x380, M6 grid 50 mm", AL),
    "YNutBlock": ("6061 nut block, Y", AL),
    "XNutBlock": ("6061 nut block, X", AL),
    "ZNutBlock": ("6061 nut block, Z", AL),
    "XCarriagePlate": ("6061 plate 20 mm, X carriage", AL),
    "ZPlate": ("6061 plate 20 mm, Z slide", AL),
    "ZCarriageRiser": ("6061 bar 34x40, Z carriage riser", AL),
    "SpindleClamp": ("6061 spindle clamp D65 (2 per spindle)", AL),
    "Spindle_1k5W": ("1.5 kW water-cooled spindle D65, ER11 + VFD", ""),
    "Spoilboard": ("MDF 18 mm, 380x380, 9 x M6 counterbored (sacrificial)", ""),
    "ISO4762_M5x20": ("Socket head cap screw ISO 4762 M5x20 12.9", "Alloy Steel"),
    "ISO4762_M6x20": ("Socket head cap screw ISO 4762 M6x20 12.9", "Alloy Steel"),
    "ISO4762_M6x30": ("Socket head cap screw ISO 4762 M6x30 12.9", "Alloy Steel"),
    "ISO4762_M6x60": ("Socket head cap screw ISO 4762 M6x60 12.9", "Alloy Steel"),
    "ISO4762_M4x40": ("Socket head cap screw ISO 4762 M4x40 12.9", "Alloy Steel"),
    "ISO4762_M6x25": ("Socket head cap screw ISO 4762 M6x25 12.9", "Alloy Steel"),
    "ISO4762_M8x30": ("Socket head cap screw ISO 4762 M8x30 12.9", "Alloy Steel"),
}


def group_of(inst):
    for name, prefixes in GROUPS:
        if inst.startswith(prefixes):
            return name
    return FRAME


def array_data(origin, x_dir, z_dir):
    x = [float(v) for v in x_dir]
    z = [float(v) for v in z_dir]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    assert abs(sum(a * b for a, b in zip(x, z))) < 1e-9, "x_dir and z_dir must be perpendicular"
    return x + y + z + [float(v) for v in origin]


def num(v):
    return f"{v:.9g}"


def main():
    (ROOT / "parts").mkdir(parents=True, exist_ok=True)
    (ROOT / "output").mkdir(parents=True, exist_ok=True)
    assert set(INFO) == set(m.PART_MODELS), set(INFO) ^ set(m.PART_MODELS)

    for part, fn in m.PART_MODELS.items():
        getattr(m, fn)().export(str(ROOT / "parts" / f"{part}.STEP"))
    print(f"{len(m.PART_MODELS)} STEP files in {ROOT / 'parts'}")

    rows = [("Assembly", "Instance", "Component", "Type",
             "r0", "r1", "r2", "r3", "r4", "r5", "r6", "r7", "r8", "tx_mm", "ty_mm", "tz_mm", "Material")]
    pl = m.placements()
    for sub in SUBS:
        for part, inst, origin, x_dir, z_dir in pl:
            if group_of(inst) == sub:
                rows.append((sub, inst, part, "part", *map(num, array_data(origin, x_dir, z_dir)), INFO[part][1]))
    identity = array_data((0, 0, 0), (1, 0, 0), (0, 0, 1))
    for sub in SUBS:   # sub-assemblies hold world coordinates, so they go in at identity
        rows.append((TOP, f"{sub}-1", sub, "assembly", *map(num, identity), ""))
    # LF line ends: BuildCNC.bas reads the file whole and splits on LF
    with open(ROOT / "output" / "placements.csv", "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
    print(f"{len(pl)} instances in {len(SUBS)} sub-assemblies -> {ROOT / 'output' / 'placements.csv'}")

    count = Counter(p[0] for p in pl)
    with open(ROOT / "BOM.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("Part", "Qty", "Description", "Material"))
        for part in m.PART_MODELS:
            w.writerow((part, count[part], INFO[part][0], INFO[part][1] or "purchased"))
    print(f"BOM -> {ROOT / 'BOM.csv'}")


if __name__ == "__main__":
    main()
