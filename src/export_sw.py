# /// script
# dependencies = []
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

import build123d as bd  # declares the CAD kernel integration for cad run
import cnc_router as m

ROOT = Path(__file__).resolve().parent.parent / "sw"
TOP = "CNC_Router_Budget_300"

# sub-assembly per instance name prefix; first match wins, the rest go to the frame
GROUPS = [
    ("CNC_ZSlide", ("Z_Rail", "Z_GuideClamp", "Z_Plate", "Z_NutBlock", "Z_Nut", "Z_SpindleClamp", "Z_Spindle")),
    ("CNC_XCarriage", ("X_Carriage", "X_Bush", "X_CarriagePlate", "X_NutBlock", "X_Nut", "Z_")),
    ("CNC_Table", ("Y_Carriage", "Y_Bush", "Y_Table", "Y_NutBlock", "Y_Nut", "Y_Spoilboard")),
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
    "Shaft_D20_L690": ("Smooth steel shaft D20 x 690 (Y); end supported", STEEL),
    "Shaft_D20_L540": ("Smooth steel shaft D20 x 540 (X); end supported", STEEL),
    "Shaft_D16_L300": ("Smooth steel shaft D16 x 300 (Z); end supported", STEEL),
    "ShaftClamp_D20": ("Custom split D20 end clamp; 20 long; M4 mount / M3 clamp", AL),
    "ShaftClamp_D16": ("Custom split D16 end clamp; 20 long; M4 mount / M3 clamp", AL),
    "BushHousing_Y": ("Custom Y plain-bush housing; 63x60x30; bore D24", AL),
    "BushHousing_X": ("Custom X plain-bush housing; 44x50x30; bore D24", AL),
    "BushHousing_Z": ("Custom Z plain-bush housing; 34x40x28; bore D20", AL),
    "PlainBush_D20_L60": ("Custom plain bush OD24 / running ID20.15 x 60 (Y); polymer fit TBD", ""),
    "PlainBush_D20_L50": ("Custom plain bush OD24 / running ID20.15 x 50 (X); polymer fit TBD", ""),
    "PlainBush_D16_L40": ("Custom plain bush OD20 / running ID16.15 x 40 (Z); polymer fit TBD", ""),
    "ThreadedRod_M12_Y": (f"M12x1.75 threaded rod L{m.screw_length(m.Y_AXIS):.0f} (Y); nominal envelope", STEEL),
    "ThreadedRod_M12_X": (f"M12x1.75 threaded rod L{m.screw_length(m.X_AXIS):.0f} (X); nominal envelope", STEEL),
    "ThreadedRod_M12_Z": (f"M12x1.75 threaded rod L{m.screw_length(m.Z_AXIS):.0f} (Z); nominal envelope", STEEL),
    "NutCartridge_M12": ("Custom flange cartridge for two captive M12 hex nuts; no preload", ""),
    "HexNut_M12": ("M12x1.75 hex nut; AF19; thickness 10", STEEL),
    "JamNut_M12": ("M12x1.75 thin jam nut; AF19; thickness 6", STEEL),
    "RodSupport_Fixed": ("Custom fixed bearing housing; two 6001 bearings; 25 long", AL),
    "RodSupport_Floating": ("Custom floating bearing housing; one 6001 with 2 mm axial seat clearance", AL),
    "Bearing_6001": ("6001 deep-groove bearing 12x28x8; fit/load rating to verify", STEEL),
    "BearingCover": ("Custom fixed-support outer-race cover; 34x34x2; M3 holes", AL),
    "BearingWasher": ("Inner-race washer 12x18x1", STEEL),
    "SupportSpacer": ("6061 plate 10 mm, 40x100, floating bearing support spacer", AL),
    "MotorBracket": ("6061 machined L bracket, custom fixed support + NEMA23", AL),
    "JawCoupler_8x12": ("Jaw coupler D25 L30, 8 mm x 12 mm", ""),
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


BOM_MATERIALS = {
    "PlainBush_D20_L60": "Polymer (grade and fit TBD)",
    "PlainBush_D20_L50": "Polymer (grade and fit TBD)",
    "PlainBush_D16_L40": "Polymer (grade and fit TBD)",
    "NutCartridge_M12": "Prototype material TBD",
}

LOOSE_HARDWARE = [
    ("ClampScrew_M3", 12, "M3 shaft clamp screws with nuts; length chosen after clamp fabrication", "purchased"),
    ("GuideMount_M4", 24, "M4 end-clamp mounting screws and matching anchors; length/anchors TBD", "purchased"),
    ("CoverScrew_M3x8", 24, "M3x8 bearing-cover screws (four per cover)", "purchased"),
    ("NutRetainer_M3", 6, "M3 radial nut-retainer set screws; length/fit TBD", "purchased"),
]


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
            w.writerow((part, count[part], INFO[part][0], BOM_MATERIALS.get(part, INFO[part][1] or "purchased")))
        w.writerows(LOOSE_HARDWARE)
    print(f"BOM -> {ROOT / 'BOM.csv'}")


if __name__ == "__main__":
    main()
