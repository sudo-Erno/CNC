"""Gantry load path for the stiffness / stress study (studies/gantry_*.json).

Base side rails, uprights, side plates, beam, X rails + blocks, X carriage plate,
Z risers + blocks, Z rails, Z plate, spindle clamp and spindle, at the worst pose:
X carriage at mid-beam, Z fully down (longest overhang). Screws, nuts and motors
are left out: rails and blocks are bonded, so they carry the cutting load here.
"""
import build123d as bd
from cad import model

import cnc_router as m

KEEP = ("Base_SideRail", "Gantry_", "X_Rail", "X_Carriage_", "X_CarriagePlate",
        "Z_Riser", "Z_Carriage_", "Z_Rail", "Z_Plate", "Z_SpindleClamp", "Z_Spindle")


# blocks with no channel clearance, so they bond to their rails (ball contact taken as rigid)
FEA_BLOCKS = {
    "HGH20CA": lambda: m.carriage_body(44, 77.5, 30, 4.6, 20, 17.5, 32, 36, 4.2, "HGH20CA", clearance=0),
    "HGH15CA": lambda: m.carriage_body(34, 61.4, 28, 4.3, 15, 15, 26, 26, 3.3, "HGH15CA", clearance=0),
}


PROFILE_CELLS = {"Profile_4080_L750": (1, 2, 750.0), "Profile_8080_L235": (2, 2, 235.0),
                 "Profile_80160_L640": (2, 4, 640.0)}


def tube_like(nw, nh, length, label):
    """Rectangular tube with the profile's outside size and MISUMI's catalog Ixx, Iyy.

    Slotted profiles bonded face to face leave sliver faces netgen cannot mesh,
    so the study swaps each for this tube: catalog bending stiffness, closed section
    (stiffer in torsion than the real slotted profile).
    """
    w, h = 40.0 * nw, 40.0 * nh
    _, i_weak, i_strong = m.HFS8_CATALOG[(nw, nh)]
    ixx, iyy = (i_strong, i_weak) if h >= w else (i_weak, i_strong)   # Ixx bends about X (uses h)
    a, b = w - 8, h - 8                # inner hollow, Newton on both moments
    for _ in range(60):
        f1 = (w * h**3 - a * b**3) / 12 - ixx
        f2 = (h * w**3 - b * a**3) / 12 - iyy
        j11, j12 = -b**3 / 12, -3 * a * b**2 / 12
        j21, j22 = -3 * b * a**2 / 12, -a**3 / 12
        det = j11 * j22 - j12 * j21
        a, b = a - (f1 * j22 - f2 * j12) / det, b - (j11 * f2 - j21 * f1) / det
    assert 0 < a < w - 2 and 0 < b < h - 2 and abs(f1) < 1 and abs(f2) < 1, (a, b)
    tube = bd.extrude(bd.Rectangle(w, h) - bd.Rectangle(a, b), length)
    tube.label = label
    return tube


@model
def gantry_fea():
    shapes = {}
    children = []
    for part, inst, origin, x_dir, z_dir in m.core_placements(table_y=0.0, carriage_x=0.0, z_up=0.0):
        if not inst.startswith(KEEP) or part.startswith("ISO4762"):
            continue
        if part not in shapes:
            if part in FEA_BLOCKS:
                shapes[part] = FEA_BLOCKS[part]()
            elif part in PROFILE_CELLS:
                shapes[part] = tube_like(*PROFILE_CELLS[part], part)
            else:
                shapes[part] = getattr(m, m.PART_MODELS[part])().shape
        s = shapes[part].moved(m.location(origin, x_dir, z_dir))
        s.label = inst
        children.append(s)
    return bd.Compound(children=children, label="Gantry")


if __name__ == "__main__":
    gantry_fea()
