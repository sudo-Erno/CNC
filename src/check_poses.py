# /// script
# dependencies = ["cad[build123d]"]
# ///
"""Collision check of the CNC router at the 8 travel corners (or poses given as table_y,carriage_x,z_up).

A screw may overlap only the part it threads into, and only up to its thread volume.
Run:  cad run src/check_poses.py            or   cad run src/check_poses.py 0,0,50
"""
import sys, itertools, math, re
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import cnc_router as m
shapes = {n: getattr(m, fn)().shape for n, fn in m.PART_MODELS.items()}
poses = [tuple(map(float, a.split(","))) for a in sys.argv[1:]] or list(itertools.product((-150, 150), (-150, 150), (0, 100)))
bad = fits = 0
worst_fit = 0.0
for ty, cx, zu in poses:
    core = m.core_placements(ty, cx, zu)
    fs = m.fasteners(core)
    target = {f[1]: f[5] for f in fs}
    pl = [(i, p, shapes[p].moved(m.location(o, a, u))) for p, i, o, a, u in core + [f[:5] for f in fs]]
    for (i1, p1, s1), (i2, p2, s2) in itertools.combinations(pl, 2):
        b1, b2 = s1.bounding_box(), s2.bounding_box()
        a0, a1, c0, c1 = tuple(b1.min), tuple(b1.max), tuple(b2.min), tuple(b2.max)
        if any(a1[k] <= c0[k] + 1e-6 or c1[k] <= a0[k] + 1e-6 for k in range(3)):
            continue
        v = (s1 & s2).volume
        if v <= 1e-3:
            continue
        pair = None
        if target.get(i1) == i2: pair = p1
        elif target.get(i2) == i1: pair = p2
        if pair:
            d, L = map(int, re.match(r"ISO4762_M(\d+)x(\d+)", pair).groups())
            bound = math.pi / 4 * (d * d - (0.8 * d) ** 2) * L
            fits += 1; worst_fit = max(worst_fit, v / bound)
            if v > bound:
                bad += 1; print("THREAD OVERLAP TOO BIG", (ty, cx, zu), i1, i2, round(v, 1), round(bound, 1))
            continue
        bad += 1; print((ty, cx, zu), i1, i2, round(v, 2))
print(f"poses {len(poses)}  thread fits {fits} (worst {worst_fit:.2f} of bound)  overlaps: {bad}")
