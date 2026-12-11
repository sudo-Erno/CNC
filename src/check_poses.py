"""Check exact component intersections at nominal pose and eight travel corners.

Run: cad run src/check_poses.py [table_y,carriage_x,z_up ...]
     cad run src/check_poses.py --self-test
Threads are nominal envelopes: only the inherited mounting screws may overlap
with their named threaded target, within the existing thread-volume bound.
A passing result does not cover fits, deflection, wear, or intermediate poses.
"""
import itertools
import math
import re
import sys

import build123d as bd
import cnc_router as m


def thread_allowance(part):
    d, length = map(int, re.fullmatch(r"ISO4762_M(\d+)x(\d+)", part).groups())
    return math.pi / 4 * (d * d - (0.8 * d) ** 2) * length


def pair_ok(volume, screw=None):
    return volume <= 1e-3 or (screw is not None and volume <= thread_allowance(screw))


def overlap_volume(a, b):
    # Exact minimum separation also guards against OCCT returning a stray
    # common solid for disjoint coaxial cylindrical surfaces.
    return 0.0 if a.distance_to(b) > 1e-6 else (a & b).volume


def self_test():
    """Plant real solid overlaps, including an excessive screw/thread overlap."""
    a = bd.Box(10, 10, 10)
    b = bd.Box(10, 10, 10).moved(bd.Location((9, 0, 0)))
    v = overlap_volume(a, b)
    assert v > 1, "overlap measurement missed the planted collision"
    assert not pair_ok(v), "planted unrelated-part collision was missed"
    assert pair_ok(v, "ISO4762_M6x20")
    assert not pair_ok(overlap_volume(a, a), "ISO4762_M6x20"), "excessive thread overlap was missed"
    assert pair_ok(overlap_volume(a, b.moved(bd.Location((20, 0, 0)))))
    print("self-test: separated solids, planted collision, and bounded/excessive thread fits detected")


def check_guides(core, shapes):
    """Measure axial gap to the end clamps and require each bush to stay on its shaft."""
    margins = []
    for part, inst, origin, x_dir, z_dir in core:
        if not inst.startswith(("Y_Rail_", "X_Rail_", "Z_Rail_")):
            continue
        tag = inst[0]
        length = shapes[part].bounding_box().size.X
        clamp_part = "ShaftClamp_D16" if tag == "Z" else "ShaftClamp_D20"
        clamp_len = shapes[clamp_part].bounding_box().size.X
        for bp, bi, bo, bx, bz in core:
            if not bp.startswith("BushHousing_") or bi[0] != tag:
                continue
            delta = tuple(bo[i] - origin[i] for i in range(3))
            u = sum(delta[i] * x_dir[i] for i in range(3))
            radial = tuple(delta[i] - u * x_dir[i] for i in range(3))
            if max(map(abs, radial)) > 1e-6:
                continue   # the carriage on the other parallel shaft
            carriage_len = shapes[bp].bounding_box().size.X
            gap = length / 2 - clamp_len - abs(u) - carriage_len / 2
            assert gap >= 1, (inst, bi, "insufficient end-clamp clearance", gap)
            margins.append(gap)
    assert len(margins) == 12, f"expected twelve shaft/carriage checks, got {len(margins)}"
    return min(margins)


def main(args):
    if args == ["--self-test"]:
        self_test()
        return
    poses = [tuple(map(float, a.split(","))) for a in args] if args else [
        (0, 0, 50), *itertools.product((-150, 150), (-150, 150), (0, 100))]
    for pose in poses:
        if len(pose) != 3 or not (-150 <= pose[0] <= 150 and -150 <= pose[1] <= 150 and 0 <= pose[2] <= 100):
            raise ValueError(f"pose outside travel: {pose}")
    shapes = {n: getattr(m, fn)().shape for n, fn in m.PART_MODELS.items()}
    # Conservative boxes transformed from each part's own bounds. All placements
    # are axis aligned; the exact solid intersection below decides each candidate.
    for part, shape in shapes.items():
        assert shape.is_valid and len(shape.solids()) == 1, (part, "invalid or disconnected part")
    boxes = {}
    for part, shape in shapes.items():
        bb = shape.bounding_box()
        boxes[part] = list(itertools.product(*zip(tuple(bb.min), tuple(bb.max))))
    cache = {}
    bad = fits = 0
    for pose in poses:
        core = m.core_placements(*pose)
        margin = check_guides(core, shapes)
        fs = m.fasteners(core)
        targets = {f[1]: f[5] for f in fs}
        pl = core + [f[:5] for f in fs]
        assert len({p[1] for p in pl}) == len(pl), "duplicate instance labels"
        placed = []
        for part, inst, origin, x_dir, z_dir in pl:
            corners = [m._frame_point((origin, x_dir, z_dir), p) for p in boxes[part]]
            low = tuple(min(p[i] for p in corners) for i in range(3))
            high = tuple(max(p[i] for p in corners) for i in range(3))
            placed.append((part, inst, origin, x_dir, z_dir, low, high))
        local_bad = 0
        for a, b in itertools.combinations(placed, 2):
            p1, i1, o1, x1, z1, lo1, hi1 = a
            p2, i2, o2, x2, z2, lo2, hi2 = b
            if any(hi1[k] <= lo2[k] + 1e-6 or hi2[k] <= lo1[k] + 1e-6 for k in range(3)):
                continue
            delta = tuple(round(o2[k] - o1[k], 8) for k in range(3))
            key = (p1, p2, x1, z1, x2, z2, delta)
            if key not in cache:
                s1 = shapes[p1].moved(m.location((0, 0, 0), x1, z1))
                s2 = shapes[p2].moved(m.location(delta, x2, z2))
                cache[key] = overlap_volume(s1, s2)
            v = cache[key]
            screw = p1 if targets.get(i1) == i2 else p2 if targets.get(i2) == i1 else None
            if v > 1e-3 and screw:
                fits += 1
            if not pair_ok(v, screw):
                bad += 1
                local_bad += 1
                print("OVERLAP", pose, i1, i2, round(v, 4), "mm^3", flush=True)
        print(f"pose {pose}: overlaps {local_bad}; minimum guide end-clamp gap {margin:.2f} mm", flush=True)
    print(f"poses {len(poses)}; thread fits {fits}; overlaps {bad}; exact candidate pairs {len(cache)}")
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
