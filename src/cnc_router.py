"""Budget CNC prototype: 300 x 300 x 100 mm travel, fixed gantry / moving table.

Motion: end-supported smooth shafts (20 mm X/Y, 16 mm Z), custom plain-bush
carriages and split end clamps; M12 x 1.75 threaded rods and captive hex nuts.
Shafts guide; threaded rods drive. Threads are represented by nominal envelopes,
not helical solids. Bush running clearance is a design allowance, not a fit spec.

Frame, motors, spindle and plate interfaces are inherited from the main design.
Custom bush housings preserve the existing plate bolt patterns; these are NOT
catalog HIWIN/SC/SK parts. Verify fits, wear, shaft deflection and backlash on a
bench prototype before selecting cutting loads. No FEA result covers this variant.
World frame: X left/right, Y front/back, Z up; all dimensions in mm.
"""
import build123d as bd
from cad import model

# --- axis positions shown in the assembly (travel 0..300 / 0..300 / 0..100) ---
TABLE_Y = model.param("table_y", 0.0, min=-150, max=150, unit="mm")
CARRIAGE_X = model.param("carriage_x", 0.0, min=-150, max=150, unit="mm")
Z_UP = model.param("z_up", 50.0, min=0, max=100, unit="mm")

# --- layout (mm) ---
BASE_L = 750.0        # base side rails / Y rail beams, along Y
CROSS_L = 560.0       # cross members between side rails
SIDE_X = 300.0        # side rail centre X
CROSS_Y = (-355.0, -120.0, 120.0, 355.0)
RAILBEAM_X = 110.0    # Y rail beam / Y rail centre X
UPRIGHT_X = 280.0
UPRIGHT_L = 235.0     # base top 80 -> beam bottom 315
BEAM_L = 640.0
XP_T = 20.0           # X carriage plate thickness
ZP_T = 20.0           # Z plate thickness
# Y stack: 30 mm X bush housing, X plate, 40 mm riser, 28 mm Z bush
# housing, Z plate and 45 mm to the spindle axis at Y = 0.
GANTRY_Y = 40 + 30 + XP_T + 40 + 28 + ZP_T + 45   # beam / upright centre Y
BEAM_FRONT = GANTRY_Y - 40
XP_BACK = BEAM_FRONT - 30
XP_FRONT = XP_BACK - XP_T
RISER_FRONT = XP_FRONT - 40
ZP_BACK = RISER_FRONT - 28
ZP_FRONT = ZP_BACK - ZP_T
Z_SCREW_Y = XP_FRONT - 35                          # MotorBracket axis height
SPINDLE_CLAMP_Z = (260.0, 330.0)                   # two clamps, bottoms at z_up = 0
BEAM_END_Z = (335.0, 375.0, 415.0, 455.0)          # 80160 cell centres (end bores)
NUT_HOLE_ANGLES = (0, 45, 135, 180, 225, 315)      # cartridge mounting flange
Y_NUT_BLOCK_BOLTS = ((-25, -15), (-25, 15), (25, -15), (25, 15))
M6_CBORE = 6.5
M5_CBORE = 5.5    # X plate front: M5 heads under the Z risers and spacer
M4_CBORE = 4.5    # Z riser back: M4 heads for the Z bush housing (thread M4 x 5 in the housing)
Z_RISER_BOLT_Z = (385.0, 495.0, 530.0)      # riser -> X plate M6, clear of the M5 counterbores
SPOIL_T = 18.0                                     # MDF spoilboard
SPOIL_CBORE = 10.0                                 # M6 heads 4 mm below the surface
SPOIL_BOLTS = tuple((x, y) for x in (-150, 0, 150) for y in (-150, 0, 150))
assert abs(ZP_FRONT - 45) < 1e-9, "spindle axis must stay at Y = 0"
BEAM_Z0 = 315.0
X_RAIL_Z = (345.0, 445.0)
Z_RAIL_X = 75.0
ZS = 65.0              # Z slide sits 65 mm above the spindle body bottom (spindle hangs below the plate)
Z_CARRIAGE_Z = (340.0 + ZS, 440.0 + ZS)
Z_RISER_Z0 = 305 + ZS                       # riser bottom
CARRIAGE_PITCH = 60.0  # X carriages at +-60 from plate centre
Y_CARRIAGE_Y = 130.0   # Y carriages at +-130 from table centre

# axis lines: (bf_out, bk_in) along the screw, support base height above axis = 25
Y_AXIS = dict(bf_out=-355.0, bk_in=332.0)
X_AXIS = dict(bf_out=-305.0, bk_in=280.0)
Z_AXIS = dict(bf_out=340.0 + ZS, bk_in=535.0 + ZS)

ALU = "#b9c0c8"
ALU_DARK = "#8e9aa8"
STEEL = "#5b6470"
BLOCK = "#2f3a45"
BLACK = "#1f1f1f"
SPINDLE = "#dcdcdc"


def _bounds(r):
    return bd.Box(r[1] - r[0], r[3] - r[2], r[5] - r[4]).moved(
        bd.Location(((r[0] + r[1]) / 2, (r[2] + r[3]) / 2, (r[4] + r[5]) / 2)))


def _cyl(d, length, origin, axis="z"):
    """Cylinder of diameter d starting at origin and running +length along axis."""
    c = bd.Cylinder(d / 2, abs(length), align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    if length < 0:
        c = c.moved(bd.Location((0, 0, length)))
    rot = {"z": (0, 0, 0), "x": (0, 90, 0), "y": (-90, 0, 0)}[axis]
    return c.moved(bd.Location(origin, rot))


def _finish(shape, label, color):
    shape.label = label
    shape.color = color
    return shape


# ----------------------------------------------------------------- profiles
# MISUMI HFS8 (8 series, 10 mm slot, M8). Catalog section data (area mm^2, I mm^4):
#   HFS8-4080   1109   19.8e4 / 71.9e4
#   HFS8-8080   1691   129.1e4 both
#   HFS8-80160  3891   295e4 / 1001e4    10.51 kg/m
# MISUMI blocks drawing downloads, so the slot is drawn from its published
# opening (10 mm) and the walls below were sized against those numbers:
# 80160 matches area and I within 1 %, 4080 is ~12 % and 8080 ~17 % stiffer.
# The FEA uses tubes matched to the catalog I instead (src/fea_gantry.py).
HFS8_CATALOG = {(1, 2): (1109.0, 19.8e4, 71.9e4), (2, 2): (1691.0, 129.1e4, 129.1e4),
                (2, 4): (3891.0, 295e4, 1001e4)}
SLOT_W = 10.0      # slot opening
SLOT_LIP = 3.5     # lip thickness
SLOT_CAV = 10.0    # undercut half width
CORE = 7.0         # core half size around the centre bore
BORE = 7.0         # centre bore, M8 tap
WEB = 2.5          # diagonal web from core to corner
HOLLOW = 24.0      # square hollow between neighbouring cells
WALL = 2.2         # outer wall around the corner pockets


def profile_body(nw, nh, length, label):
    """MISUMI HFS8 profile: nw x nh cells of 40 mm, extruded along +Z."""
    return _finish(bd.extrude(profile_section(nw, nh), length), label, ALU)


def _slot_cavity():
    """T-slot of a cell face at +Y (cell centre at origin), opening through the face."""
    def hw(y):
        return min(y - WEB / 2 ** 0.5, SLOT_CAV)
    y0, y1 = CORE, 20 - SLOT_LIP
    pts = [(-hw(y0), y0), (hw(y0), y0), (hw(y1), y1), (SLOT_W / 2, y1), (SLOT_W / 2, 21),
           (-SLOT_W / 2, 21), (-SLOT_W / 2, y1), (-hw(y1), y1)]
    return bd.Polygon(*pts, align=None)


def profile_section(nw, nh):
    w, h = 40.0 * nw, 40.0 * nh
    sk = bd.Rectangle(w, h)
    cuts = []
    cav = _slot_cavity()
    for i in range(nw):
        for j in range(nh):
            cx, cy = -w / 2 + 20 + 40 * i, -h / 2 + 20 + 40 * j
            cuts.append(bd.Pos(cx, cy) * bd.Circle(BORE / 2))
            sides = [a for a, on in ((0, j == nh - 1), (180, j == 0), (-90, i == nw - 1), (90, i == 0)) if on]
            for ang in sides:
                cuts.append(bd.Pos(cx, cy) * bd.Rot(0, 0, ang) * cav)
    for i in range(nw):          # hollows where cells meet
        for j in range(nh):
            for di, dj in ((0, 1), (1, 0), (1, 1)):
                if i + di < nw and j + dj < nh:
                    x = -w / 2 + 20 + 40 * i + 20 * di
                    y = -h / 2 + 20 + 40 * j + 20 * dj
                    cuts.append(bd.Pos(x, y) * bd.Rectangle(HOLLOW, HOLLOW))
    for sx in (-1, 1):           # corner pockets
        for sy in (-1, 1):
            x1, y1 = sx * (w / 2 - WALL), sy * (h / 2 - WALL)
            x0, y0 = sx * (w / 2 - 10 + WALL), sy * (h / 2 - 10 + WALL)
            cuts.append(bd.Pos((x0 + x1) / 2, (y0 + y1) / 2) * bd.Rectangle(abs(x1 - x0), abs(y1 - y0)))
    for c in cuts:
        sk = sk - c
    assert len(sk.faces()) == 1, "profile section fell apart"
    return sk


@model
def profile_4080_l750():
    return profile_body(1, 2, BASE_L, "Profile_4080_L750")


@model
def profile_4080_l560():
    return profile_body(1, 2, CROSS_L, "Profile_4080_L560")


@model
def profile_8080_l235():
    return profile_body(2, 2, UPRIGHT_L, "Profile_8080_L235")


@model
def profile_80160_l640():
    return profile_body(2, 4, BEAM_L, "Profile_80160_L640")


# ----------------------------------------------------------------- prototype motion
SHAFT_XY_D = 20.0
SHAFT_Z_D = 16.0
ROD_D = 12.0
ROD_PITCH = 1.75
BUSH_CLEARANCE = 0.15     # diametral allowance, tune to material and shaft finish
GUIDE_SPECS = {
    # shaft length, diameter, centre above mount, end-clamp length, carriage length
    "Y": (690.0, SHAFT_XY_D, 15.0, 20.0, 60.0),
    "X": (540.0, SHAFT_XY_D, 15.0, 20.0, 50.0),
    "Z": (300.0, SHAFT_Z_D, 14.0, 20.0, 40.0),
}


def shaft_body(length, diameter, height, label):
    return _finish(_cyl(diameter, length, (-length / 2, 0, height), "x"), label, STEEL)


@model
def shaft_20_l690():
    return shaft_body(690, 20, 15, "Shaft_D20_L690")


@model
def shaft_20_l540():
    return shaft_body(540, 20, 15, "Shaft_D20_L540")


@model
def shaft_16_l300():
    return shaft_body(300, 16, 14, "Shaft_D16_L300")


def end_clamp_body(d, h, width, bolt_pitch, label):
    """Custom split shaft clamp: 5 mm foot, two M4 clearance mount holes.

    M3 cross clamp screw (purchased, not modelled) at 12 mm above shaft centre.
    The foot bears on the supporting plate/profile; slot fasteners are not shown.
    """
    top = h + 14
    c = _bounds((-10, 10, -width / 2, width / 2, 0, 5))
    c = c + _bounds((-10, 10, -d / 2 - 4, d / 2 + 4, 0, top))
    c = c - _cyl(d, 22, (-11, 0, h), "x")
    c = c - _bounds((-11, 11, -0.4, 0.4, h, top + 1))
    for y in (-bolt_pitch / 2, bolt_pitch / 2):
        c = c - _cyl(4.5, 7, (0, y, -1))
    c = c - _cyl(3.4, width + 2, (0, -width / 2 - 1, h + 12), "y")
    return _finish(c, label, ALU_DARK)


@model
def shaft_clamp_20():
    return end_clamp_body(20, 15, 46, 38, "ShaftClamp_D20")


@model
def shaft_clamp_16():
    return end_clamp_body(16, 14, 40, 32, "ShaftClamp_D16")


def bush_housing_body(w, length, height, centre, bore, pitch_w, pitch_l, tap, label):
    """Custom housing; its top is the original carriage mounting interface."""
    b = _bounds((-length / 2, length / 2, -w / 2, w / 2, 0, height))
    b = b - _cyl(bore, length + 2, (-length / 2 - 1, 0, centre), "x")
    for x in (-pitch_l / 2, pitch_l / 2):
        for y in (-pitch_w / 2, pitch_w / 2):
            b = b - _cyl(tap, -8, (x, y, height + 0.01))
    return _finish(b, label, BLOCK)


@model
def bush_housing_y():
    return bush_housing_body(63, 60, 30, 15, 24, 53, 40, 5.0, "BushHousing_Y")


@model
def bush_housing_x():
    return bush_housing_body(44, 50, 30, 15, 24, 32, 36, 4.2, "BushHousing_X")


@model
def bush_housing_z():
    return bush_housing_body(34, 40, 28, 14, 20, 26, 26, 3.3, "BushHousing_Z")


def plain_bush_body(d, od, length, centre, label):
    b = _cyl(od, length, (-length / 2, 0, centre), "x")
    b = b - _cyl(d + BUSH_CLEARANCE, length + 2, (-length / 2 - 1, 0, centre), "x")
    return _finish(b, label, "#d9bb7a")


@model
def plain_bush_20_l60():
    return plain_bush_body(20, 24, 60, 15, "PlainBush_D20_L60")


@model
def plain_bush_20_l50():
    return plain_bush_body(20, 24, 50, 15, "PlainBush_D20_L50")


@model
def plain_bush_16_l40():
    return plain_bush_body(16, 20, 40, 14, "PlainBush_D16_L40")


def screw_length(ax):
    return ax["bk_in"] - ax["bf_out"] + 55


def threaded_rod_body(ax, label):
    return _finish(_cyl(ROD_D, screw_length(ax), (0, 0, 0), "x"), label, STEEL)


@model
def threaded_rod_y():
    return threaded_rod_body(Y_AXIS, "ThreadedRod_M12_Y")


@model
def threaded_rod_x():
    return threaded_rod_body(X_AXIS, "ThreadedRod_M12_X")


@model
def threaded_rod_z():
    return threaded_rod_body(Z_AXIS, "ThreadedRod_M12_Z")


def hex_prism(af, length, start):
    # Polygon across flats is af, axis local X; angular alignment shared by pockets/nuts.
    h = bd.extrude(bd.RegularPolygon(af / (3 ** 0.5), 6), length)
    return h.moved(bd.Location((start, 0, 0), (0, 90, 0)))


@model
def nut_m12():
    n = hex_prism(19, 10, 0) - _cyl(12, 12, (-1, 0, 0), "x")
    return _finish(n, "HexNut_M12", "#aa9259")


@model
def jam_nut_m12():
    n = hex_prism(19, 6, 0) - _cyl(12, 8, (-1, 0, 0), "x")
    return _finish(n, "JamNut_M12", STEEL)


@model
def threaded_nut_cartridge():
    """Custom flange cartridge with two captive M12 nuts, no preload claimed.

    Both end pockets open outward for insertion. Small radial M3 set screws
    retain the nuts (holes shown, screws counted as loose hardware in the BOM).
    """
    n = _cyl(48, 10, (0, 0, 0), "x")
    for sz in (1, -1):
        n = n - _bounds((-1, 11, -25, 25, min(sz * 20, sz * 25), max(sz * 20, sz * 25)))
    n = n + _cyl(28, 35, (10, 0, 0), "x")
    n = n - _cyl(12.5, 47, (-1, 0, 0), "x")
    for start in (0, 35):
        n = n - hex_prism(19.2, 10.01, start)
        n = n - _cyl(2.5, 8, (start + 5, 0, 8))
    for ang in NUT_HOLE_ANGLES:
        p = bd.Vector(0, 19, 0).rotate(bd.Axis.X, ang)
        n = n - _cyl(5.5, 12, (-1, p.Y, p.Z), "x")
    return _finish(n, "NutCartridge_M12", "#607d8b")


def support_body(length, seats, label):
    """Custom bearing housing: 6001 bearings (12 x 28 x 8), 25 mm axis height.

    Covers retain outer races; washers and jam nuts locate the fixed inner races.
    Floating support has axial seat clearance and no shaft locknuts.
    """
    s = _bounds((0, length, -30, 30, -25, -14.5)) + _bounds((0, length, -17, 17, -25, 18))
    s = s - _cyl(20, length + 2, (-1, 0, 0), "x")
    for x, ln in seats:
        s = s - _cyl(28, ln, (x, 0, 0), "x")
    for y in (23, -23):
        s = s - _cyl(6.6, 12, (length / 2, y, -26))
    for y in (-12, 12):
        for z in (-12, 12):
            s = s - _cyl(2.5, length + 2, (-1, y, z), "x")
    return _finish(s, label, ALU_DARK)


@model
def rod_fixed_support():
    return support_body(25, ((0, 8), (17, 8)), "RodSupport_Fixed")


@model
def rod_float_support():
    return support_body(20, ((5, 10),), "RodSupport_Floating")


@model
def bearing_6001():
    b = _cyl(28, 8, (0, 0, 0), "x") - _cyl(12, 10, (-1, 0, 0), "x")
    return _finish(b, "Bearing_6001_12x28x8", STEEL)


@model
def bearing_cover():
    p = _bounds((0, 2, -17, 17, -17, 17)) - _cyl(23, 4, (-1, 0, 0), "x")
    for y in (-12, 12):
        for z in (-12, 12):
            p = p - _cyl(3.4, 4, (-1, y, z), "x")
    return _finish(p, "BearingCover", ALU_DARK)


@model
def bearing_washer():
    return _finish(_cyl(18, 1, (0, 0, 0), "x") - _cyl(12, 3, (-1, 0, 0), "x"),
                   "BearingWasher_12x18x1", STEEL)


@model
def support_spacer():
    s = _bounds((0, 40, -50, 50, 0, 10))
    for y in (23, -23):
        s = s - _cyl(5.0, 12, (20, y, -1))          # M6 tapped, floating support bolts (6.6 holes)
    for a, w in ((10, 40), (10, -40), (35, 20), (35, -20)):
        s = s - _cyl(6.6, 12, (a, w, -1))           # M6 to profile slot (Y: a=10, X: w=+-20)
    return _finish(s, "SupportSpacer", ALU_DARK)


@model
def motor_bracket():
    """Base carries custom fixed support; 8 mm motor plate, axis 35 above base."""
    b = _bounds((0, 80, -50, 50, 0, 10)) + _bounds((72, 80, -50, 50, 0, 70))
    b = b - _cyl(38.5, 10, (71, 0, 35), "x")
    for sy in (1, -1):
        for sz in (1, -1):
            b = b - _cyl(5.5, 10, (71, sy * 23.57, 35 + sz * 23.57), "x")
    for y in (23, -23):
        b = b - _cyl(5.0, 12, (22.5, y, -1))        # M6 tapped, fixed support bolts (6.6 holes)
    for a, w in ((33, 40), (33, -40), (50, 20), (50, -20), (62, 20), (62, -20)):
        b = b - _cyl(6.6, 12, (a, w, -1))           # M6 to profile slot (Y: a=33, X: w=+-20)
    return _finish(b, "MotorBracket", ALU_DARK)


@model
def jaw_coupler_8x12():
    c = _cyl(25, 30, (0, 0, 0), "x")
    c = c - _cyl(12, 17, (-1, 0, 0), "x") - _cyl(8, 16, (15, 0, 0), "x")
    return _finish(c, "JawCoupler_D25L30_8x12", "#c9a227")


@model
def nema23_closed_loop():
    """Face at x=0, body along +X, shaft along -X. 76 mm body + 22 mm encoder."""
    m = _bounds((0, 76, -28.2, 28.2, -28.2, 28.2))
    m = bd.fillet(m.edges().filter_by(bd.Axis.X), 4)
    m = m + _bounds((76, 98, -27, 27, -27, 27))
    m = m + _cyl(38.1, -1.6, (0, 0, 0), "x") + _cyl(8, -21, (0, 0, 0), "x")
    for sy in (1, -1):
        for sz in (1, -1):
            m = m - _cyl(5.0, 6, (-0.01, sy * 23.57, sz * 23.57), "x")
    return _finish(m, "NEMA23_CL_2.2Nm", BLACK)


# ----------------------------------------------------------------- machined plates
@model
def gantry_side_plate():
    p = _bounds((0, 12, -80, 80, 0, 475))
    for z in (20, 60, 120, 200, 280) + BEAM_END_Z:
        for y in (-20, 20):
            p = p - _cyl(8.5, 14, (-1, y, z), "x")   # M8: T-nuts (z <= 280), beam end bores above
    return _finish(p, "GantrySidePlate_12", ALU_DARK)


@model
def table_plate():
    t = _bounds((-190, 190, -190, 190, 0, 15))
    for i in range(-3, 4):
        for j in range(-3, 4):
            t = t - _cyl(5.0, 17, (50 * i, 50 * j, -1))   # M6 tapped work grid
    for sx in (1, -1):
        for sy in (1, -1):
            for dx in (26.5, -26.5):
                for dy in (20, -20):
                    t = t - _cbore_m6(sx * RAILBEAM_X + dx, sy * Y_CARRIAGE_Y + dy, 15)
    for x, y in Y_NUT_BLOCK_BOLTS:
        t = t - _cbore_m6(x, y, 15)
    return _finish(t, "TablePlate_380x380x15", ALU)


def _cbore_m6(x, y, top):
    """M6 ISO 4762 counterbore from the top face: 6.6 thru, 11 x 6.5 deep (head 6 sits 0.5 below)."""
    return _cyl(6.6, top + 2, (x, y, -1)) + _cyl(11, M6_CBORE + 1, (x, y, top - M6_CBORE))


@model
def spoilboard():
    """18 mm MDF sacrificial top, screwed to the table's M6 grid; heads 4 mm below the surface."""
    t = _bounds((-190, 190, -190, 190, 0, SPOIL_T))
    for x, y in SPOIL_BOLTS:
        t = t - (_cyl(6.6, SPOIL_T + 2, (x, y, -1)) + _cyl(11, SPOIL_CBORE + 1, (x, y, SPOIL_T - SPOIL_CBORE)))
    return _finish(t, f"Spoilboard_MDF_380x380x{SPOIL_T:.0f}", "#c8a57a")


def _nut_bolts(axis, face, along_sign):
    """6 x M5 tapped holes under the nut flange holes, in the block's frame.

    The nut frames (see placements) map the flange point (0, 19 cos a, 19 sin a) to
    Y: (-19 cos a, ., 19 sin a), X: (., 19 cos a, 19 sin a), Z: (-19 cos a, 19 sin a, .).
    """
    import math
    cuts = []
    for a in NUT_HOLE_ANGLES:
        u, v = 19 * math.cos(math.radians(a)), 19 * math.sin(math.radians(a))
        pos = {"y": (-u, face, v), "x": (face, u, v), "z": (-u, v, face)}[axis]
        cuts.append(_cyl(4.2, along_sign * 12, pos, axis))
    return cuts


@model
def y_nut_block():
    """Under the table; local origin on the screw axis at the block centre."""
    b = _bounds((-35, 35, -25, 25, -30, 35))
    b = b - _cyl(28.5, 52, (0, -26, 0), "y")
    for c in _nut_bolts("y", -25.01, 1):
        b = b - c
    for x, y in Y_NUT_BLOCK_BOLTS:
        b = b - _cyl(5.0, 16, (x, y, 35 - 15))    # M6 tapped, from the table
    return _finish(b, "YNutBlock", ALU_DARK)


@model
def x_nut_block():
    """Behind the X carriage plate, over the beam; origin on the screw axis."""
    b = _bounds((-25, 25, -70, 37, -30, 30))
    b = b - _cyl(28.5, 52, (-26, 0, 0), "x")
    for c in _nut_bolts("x", -25.01, 1):
        b = b - c
    for x in (-15, 15):
        for z in (-18, 18):
            b = b - _cyl(5.0, 16, (x, -70 - 0.01, z), "y")   # M6 from the carriage plate
    return _finish(b, "XNutBlock", ALU_DARK)


@model
def z_nut_block():
    """L block on the back of the Z plate; origin on the screw axis at its top-plate bottom."""
    b = _bounds((-30, 30, -33, 27, 0, 15)) + _bounds((-30, 30, -33, -23, -40, 0))
    b = b - _cyl(28.5, 17, (0, 0, -1))
    for c in _nut_bolts("z", 15.01, -1):
        b = b - c
    for x in (-18, 18):
        b = b - _cyl(5.0, 12, (x, -33 - 0.01, -25), "y")      # M6 from the Z plate
    return _finish(b, "ZNutBlock", ALU_DARK)


@model
def x_carriage_plate():
    p = _bounds((-100, 100, -XP_T, 0, 0, 310 + ZS))
    for x0 in (CARRIAGE_PITCH, -CARRIAGE_PITCH):
        for zr in X_RAIL_Z:
            for dx in (18, -18):
                for dz in (16, -16):
                    p = p - _cyl(5.5, -XP_T - 2, (x0 + dx, 1, zr - 300 + dz), "y")   # M5 to X bush housing,
                    p = p - _cyl(9.5, M5_CBORE + 1, (x0 + dx, -XP_T - 1, zr - 300 + dz), "y")  # head flush
    for x in (-15, 15):
        for z in (-18, 18):
            p = p - _cyl(6.6, -XP_T - 2, (x, 1, 510 - 300 + z), "y")           # M6 to XNutBlock
    for x in (-Z_RAIL_X, Z_RAIL_X):
        for z in Z_RISER_BOLT_Z:                                            # M6 to the Z risers, from the back
            p = p - _cyl(6.6, -XP_T - 2, (x, 1, z - 300), "y") - _cyl(11, -M6_CBORE - 1, (x, 1, z - 300), "y")
    return _finish(p, f"XCarriagePlate_200x{310 + ZS:.0f}x{XP_T:.0f}", ALU)


@model
def z_plate():
    p = _bounds((-95, 95, -ZP_T, 0, 0, 300))
    for x in (-18, 18):
        p = p - _cyl(6.6, -ZP_T - 2, (x, 1, 210 - 25), "y")    # M6 to ZNutBlock tab (nut at plate z 210)
    for x in (-30, 30):
        for zc in SPINDLE_CLAMP_Z:
            for z in (15, 45):
                p = p - _cyl(6.6, -ZP_T - 2, (x, 1, zc + z - 190 - ZS), "y")   # M6 to spindle clamps
    return _finish(p, f"ZPlate_190x300x{ZP_T:.0f}", ALU)


@model
def z_riser():
    """Front (y=0) carries two custom Z bush housings, back (y=40) sits on the X carriage plate.

    Assembly: blocks onto the riser with M4 from its back (heads counterbored),
    then the riser onto the plate with M6 from the plate's back.
    """
    r = _bounds((-17, 17, 0, 40, 0, 170))
    for zc in Z_CARRIAGE_Z:
        for dx in (13, -13):
            for dz in (13, -13):
                z = zc - Z_RISER_Z0 + dz
                r = r - _cyl(4.5, 42, (dx, -1, z), "y") - _cyl(8, M4_CBORE + 1, (dx, 40 - M4_CBORE, z), "y")
    for z in Z_RISER_BOLT_Z:
        r = r - _cyl(5.0, -15, (0, 40.01, z - Z_RISER_Z0), "y")       # M6 tapped, from the X plate
    return _finish(r, "ZCarriageRiser_34x40x170", ALU_DARK)


@model
def spindle_clamp():
    """65 mm clamp; origin on the spindle axis at the clamp bottom."""
    c = _bounds((-45, 45, -42.5, 45, 0, 60))
    c = c - _cyl(65, 62, (0, 0, -1))
    c = c - _bounds((-1.5, 1.5, -44, -30, -1, 61))                       # clamp slot
    for z in (15, 45):
        c = c - _cyl(6.6, 44.5, (-46, -37, z), "x") - _cyl(5.0, 27, (-2, -37, z), "x")   # M6 pinch bolt
    for x in (-30, 30):
        for z in (15, 45):
            c = c - _cyl(5.0, -16, (x, 45.01, z), "y")                   # M6 tapped from Z plate
    return _finish(c, "SpindleClamp_D65", ALU_DARK)


@model
def spindle_1k5w():
    """65 x 195 body, ER11 collet nut below. Origin on the axis at the body bottom."""
    s = _cyl(65, 195, (0, 0, 0)) + _cyl(19, -12, (0, 0, 0))
    for x in (-15, 15):
        s = s + _cyl(8, 15, (x, 15, 195))                                  # coolant nipples
    s = s + _cyl(20, 18, (0, -18, 195))                                    # 4-pin aviation plug
    return _finish(s, "Spindle_1.5kW_D65_ER11", SPINDLE)


# ----------------------------------------------------------------- fasteners
# ISO 4762 socket head cap screws, class 12.9: d -> (head dk, head k, socket s, socket t)
ISO4762 = {4: (7.0, 4.0, 3.0, 2.0), 5: (8.5, 5.0, 4.0, 2.5), 6: (10.0, 6.0, 5.0, 3.0), 8: (13.0, 8.0, 6.0, 4.0)}


def shcs_body(d, length, label):
    """Bearing face at z=0, head above, shank down to z=-length (thread drawn at nominal d)."""
    dk, k, sock, t = ISO4762[d]
    s = _cyl(dk, k, (0, 0, 0)) + _cyl(d, -length, (0, 0, 0))
    hexagon = bd.extrude(bd.RegularPolygon(sock / 3 ** 0.5, 6), t + 0.01).moved(bd.Location((0, 0, k - t)))
    return _finish(s - hexagon, label, BLACK)


@model
def iso4762_m4x40():
    return shcs_body(4, 40, "ISO4762_M4x40")


@model
def iso4762_m6x25():
    return shcs_body(6, 25, "ISO4762_M6x25")


@model
def iso4762_m5x20():
    return shcs_body(5, 20, "ISO4762_M5x20")


@model
def iso4762_m6x20():
    return shcs_body(6, 20, "ISO4762_M6x20")


@model
def iso4762_m6x30():
    return shcs_body(6, 30, "ISO4762_M6x30")


@model
def iso4762_m6x60():
    return shcs_body(6, 60, "ISO4762_M6x60")


@model
def iso4762_m8x30():
    return shcs_body(8, 30, "ISO4762_M8x30")


def _frame_point(frame, lp):
    o, x, z = frame
    y = (z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0])
    return tuple(o[i] + lp[0] * x[i] + lp[1] * y[i] + lp[2] * z[i] for i in range(3))


def _frame_dir(frame, ld):
    o, x, z = frame
    return tuple(a - b for a, b in zip(_frame_point(frame, ld), o))


def fasteners(P):
    """Screws for every joint that threads into a machined part, a tapped block or an
    end bore: (part, instance, origin, x_dir, z_dir, threaded-into instance).

    Each joint is given in its host's frame: head-bearing point and outward direction.
    Joints that need T-nuts (profile slots) are not here yet.
    """
    import math
    frames = {inst: (o, x, z) for _, inst, o, x, z in P}
    joints = []   # (host, screw part, local point, local outward dir, target)
    for side in "LR":
        for y in (-20, 20):
            for z in BEAM_END_Z:
                joints.append((f"Gantry_SidePlate_{side}", "ISO4762_M8x30", (12, y, z), X, "Gantry_Beam"))
    for sx, side in ((-1, "L"), (1, "R")):
        for k, sy in enumerate((-1, 1)):
            for dx in (26.5, -26.5):
                for dy in (20, -20):
                    joints.append(("Y_Table", "ISO4762_M6x20",
                                   (sx * RAILBEAM_X + dx, sy * Y_CARRIAGE_Y + dy, 15 - M6_CBORE), Z,
                                   f"Y_Carriage_{side}{k + 1}"))
    for x, y in Y_NUT_BLOCK_BOLTS:
        joints.append(("Y_Table", "ISO4762_M6x20", (x, y, 15 - M6_CBORE), Z, "Y_NutBlock"))
    for x, y in SPOIL_BOLTS:
        joints.append(("Y_Spoilboard", "ISO4762_M6x20", (x, y, SPOIL_T - SPOIL_CBORE), Z, "Y_Table"))
    for k, zr in enumerate(X_RAIL_Z):
        for j, x0 in enumerate((-CARRIAGE_PITCH, CARRIAGE_PITCH)):
            for dx in (18, -18):
                for dz in (16, -16):
                    joints.append(("X_CarriagePlate", "ISO4762_M5x20", (x0 + dx, -XP_T + M5_CBORE, zr - 300 + dz), NY,
                                   f"X_Carriage_{k + 1}{j + 1}"))
    for x in (-15, 15):
        for z in (-18, 18):
            joints.append(("X_CarriagePlate", "ISO4762_M6x30", (x, -XP_T, 210 + z), NY, "X_NutBlock"))
    for tag in "YXZ":
        for a in NUT_HOLE_ANGLES:
            u, v = 19 * math.cos(math.radians(a)), 19 * math.sin(math.radians(a))
            joints.append((f"{tag}_Nut", "ISO4762_M5x20", (0, u, v), NX, f"{tag}_NutBlock"))
        for sup, length, base in (("FixedSupport", 25, "MotorBracket"), ("FloatSupport", 20, "Spacer")):
            for y in (23, -23):
                joints.append((f"{tag}_{sup}", "ISO4762_M6x20", (length / 2, y, -25 + 10.5), Z,
                               f"{tag}_{base}"))
    for k, zc in enumerate(SPINDLE_CLAMP_Z):
        for x in (-30, 30):
            for z in (15, 45):
                joints.append(("Z_Plate", "ISO4762_M6x30", (x, 0, zc + z - 190 - ZS), Y,
                               f"Z_SpindleClamp_{k + 1}"))
        for z in (15, 45):
            joints.append((f"Z_SpindleClamp_{k + 1}", "ISO4762_M6x60", (-45, -37, z), NX,
                           f"Z_SpindleClamp_{k + 1}"))
    for x in (-18, 18):
        joints.append(("Z_Plate", "ISO4762_M6x30", (x, -ZP_T, 210 - 25), NY, "Z_NutBlock"))
    for side in "LR":
        for k, zc in enumerate(Z_CARRIAGE_Z):
            for dx in (13, -13):
                for dz in (13, -13):
                    joints.append((f"Z_Riser_{side}", "ISO4762_M4x40", (dx, 40 - M4_CBORE, zc - Z_RISER_Z0 + dz), Y,
                                   f"Z_Carriage_{side}{k + 1}"))
        for z in Z_RISER_BOLT_Z:
            joints.append(("X_CarriagePlate", "ISO4762_M6x25", ((-1 if side == "L" else 1) * Z_RAIL_X, -M6_CBORE, z - 300),
                           Y, f"Z_Riser_{side}"))

    out, count = [], {}
    for host, part, lp, ld, target in joints:
        n = count[host] = count.get(host, 0) + 1
        zd = tuple(round(v, 12) for v in _frame_dir(frames[host], ld))
        xd = (0, 0, 1) if abs(zd[2]) < 0.9 else (1, 0, 0)
        out.append((part, f"{host}_S{n}", _frame_point(frames[host], lp), xd, zd, target))
    return out


# ----------------------------------------------------------------- placements
PART_MODELS = {
    "Profile_4080_L750": "profile_4080_l750", "Profile_4080_L560": "profile_4080_l560",
    "Profile_8080_L235": "profile_8080_l235", "Profile_80160_L640": "profile_80160_l640",
    "GantrySidePlate_12": "gantry_side_plate",
    "Shaft_D20_L690": "shaft_20_l690", "Shaft_D20_L540": "shaft_20_l540", "Shaft_D16_L300": "shaft_16_l300",
    "ShaftClamp_D20": "shaft_clamp_20", "ShaftClamp_D16": "shaft_clamp_16",
    "BushHousing_Y": "bush_housing_y", "BushHousing_X": "bush_housing_x", "BushHousing_Z": "bush_housing_z",
    "PlainBush_D20_L60": "plain_bush_20_l60", "PlainBush_D20_L50": "plain_bush_20_l50", "PlainBush_D16_L40": "plain_bush_16_l40",
    "ThreadedRod_M12_Y": "threaded_rod_y", "ThreadedRod_M12_X": "threaded_rod_x", "ThreadedRod_M12_Z": "threaded_rod_z",
    "NutCartridge_M12": "threaded_nut_cartridge", "HexNut_M12": "nut_m12", "JamNut_M12": "jam_nut_m12",
    "RodSupport_Fixed": "rod_fixed_support", "RodSupport_Floating": "rod_float_support",
    "Bearing_6001": "bearing_6001", "BearingCover": "bearing_cover", "BearingWasher": "bearing_washer",
    "SupportSpacer": "support_spacer", "MotorBracket": "motor_bracket",
    "JawCoupler_8x12": "jaw_coupler_8x12", "NEMA23_CL": "nema23_closed_loop",
    "TablePlate": "table_plate", "YNutBlock": "y_nut_block", "XNutBlock": "x_nut_block",
    "ZNutBlock": "z_nut_block", "XCarriagePlate": "x_carriage_plate", "ZPlate": "z_plate",
    "ZCarriageRiser": "z_riser", "SpindleClamp": "spindle_clamp", "Spindle_1k5W": "spindle_1k5w",
    "Spoilboard": "spoilboard",
    "ISO4762_M4x40": "iso4762_m4x40", "ISO4762_M6x25": "iso4762_m6x25",
    "ISO4762_M5x20": "iso4762_m5x20", "ISO4762_M6x20": "iso4762_m6x20",
    "ISO4762_M6x30": "iso4762_m6x30", "ISO4762_M6x60": "iso4762_m6x60", "ISO4762_M8x30": "iso4762_m8x30",
}

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
NX, NY = (-1, 0, 0), (0, -1, 0)


def axis_train(tag, ax, a_dir, up, axis_pt):
    """Supports, spacer, bracket, coupler, motor and screw for one axis.

    axis_pt(u) -> world point on the screw axis at coordinate u along a_dir;
    up is the direction from the mounting surface to the axis (35 mm, 10 of it plate).
    """
    def mount(u, h):   # point on mounting surface (h=0) .. axis (h=35)
        p = axis_pt(u)
        return tuple(p[i] - up[i] * (35 - h) for i in range(3))

    bf, bk = ax["bf_out"], ax["bk_in"]
    parts = [
        ("SupportSpacer", f"{tag}_Spacer", mount(bf - 10, 0), a_dir, up),
        ("RodSupport_Floating", f"{tag}_FloatSupport", axis_pt(bf), a_dir, up),
        ("MotorBracket", f"{tag}_MotorBracket", mount(bk - 10, 0), a_dir, up),
        ("RodSupport_Fixed", f"{tag}_FixedSupport", axis_pt(bk), a_dir, up),
        ("JawCoupler_8x12", f"{tag}_Coupler", axis_pt(bk + 34), a_dir, up),
        ("NEMA23_CL", f"{tag}_Motor", axis_pt(bk + 70), a_dir, up),
        (f"ThreadedRod_M12_{tag}", f"{tag}_Screw", axis_pt(bf - 10), a_dir, up),
    ]
    for k, u in enumerate((bf + 6, bk, bk + 17)):
        parts.append(("Bearing_6001", f"{tag}_Bearing_{k + 1}", axis_pt(u), a_dir, up))
    for k, u in enumerate((bk - 2, bk + 25)):
        parts.append(("BearingCover", f"{tag}_BearingCover_{k + 1}", axis_pt(u), a_dir, up))
    for k, u in enumerate((bk - 1, bk + 25)):
        parts.append(("BearingWasher", f"{tag}_BearingWasher_{k + 1}", axis_pt(u), a_dir, up))
    for k, u in enumerate((bk - 7, bk + 26)):
        parts.append(("JamNut_M12", f"{tag}_JamNut_{k + 1}", axis_pt(u), a_dir, up))
    return parts


def guide_parts(tag, suffix, shaft, housing, bush, origin, x_dir, z_dir, offsets):
    length, d, height, clamp_len, carriage_len = GUIDE_SPECS[tag]
    parts = [(shaft, f"{tag}_Rail_{suffix}", origin, x_dir, z_dir)]
    clamp = "ShaftClamp_D16" if tag == "Z" else "ShaftClamp_D20"
    for k, u in enumerate((-length / 2 + clamp_len / 2, length / 2 - clamp_len / 2)):
        o = tuple(origin[i] + u * x_dir[i] for i in range(3))
        parts.append((clamp, f"{tag}_GuideClamp_{suffix}{k + 1}", o, x_dir, z_dir))
    for inst, o in offsets:
        parts.append((housing, inst, o, x_dir, z_dir))
        parts.append((bush, inst.replace("Carriage", "Bush"), o, x_dir, z_dir))
    return parts


def placements(table_y=TABLE_Y, carriage_x=CARRIAGE_X, z_up=Z_UP):
    """Every component: (part, instance, origin, x_dir, z_dir)."""
    P = core_placements(table_y, carriage_x, z_up)
    return P + [f[:5] for f in fasteners(P)]


def core_placements(table_y=TABLE_Y, carriage_x=CARRIAGE_X, z_up=Z_UP):
    c, xc, dz = table_y, carriage_x, z_up
    P = []
    # base
    for s in (-1, 1):
        P.append(("Profile_4080_L750", f"Base_SideRail_{'L' if s < 0 else 'R'}",
                  (s * SIDE_X, -BASE_L / 2, 40), X, Y))
        P.append(("Profile_4080_L750", f"Y_RailBeam_{'L' if s < 0 else 'R'}",
                  (s * RAILBEAM_X, -BASE_L / 2, 100), Z, Y))
    for i, y in enumerate(CROSS_Y):
        P.append(("Profile_4080_L560", f"Base_Cross_{i + 1}", (-CROSS_L / 2, y, 40), Y, X))
    # gantry
    for s in (-1, 1):
        side = "L" if s < 0 else "R"
        P.append(("Profile_8080_L235", f"Gantry_Upright_{side}", (s * UPRIGHT_X, GANTRY_Y, 80), X, Z))
        P.append(("GantrySidePlate_12", f"Gantry_SidePlate_{side}", (s * 320, GANTRY_Y, 0), (s, 0, 0), Z))
    P.append(("Profile_80160_L640", "Gantry_Beam", (-BEAM_L / 2, GANTRY_Y, BEAM_Z0 + 80), Y, X))
    # Y axis
    for s in (-1, 1):
        side = "L" if s < 0 else "R"
        P += guide_parts("Y", side, "Shaft_D20_L690", "BushHousing_Y", "PlainBush_D20_L60",
                         (s * RAILBEAM_X, 0, 120), Y, Z,
                         [(f"Y_Carriage_{side}{k + 1}", (s * RAILBEAM_X, c + dy, 120))
                          for k, dy in enumerate((-Y_CARRIAGE_Y, Y_CARRIAGE_Y))])
    P.append(("TablePlate", "Y_Table", (0, c, 150), X, Z))
    P.append(("Spoilboard", "Y_Spoilboard", (0, c, 165), X, Z))
    P.append(("YNutBlock", "Y_NutBlock", (0, c, 115), X, Z))
    P.append(("NutCartridge_M12", "Y_Nut", (0, c - 35, 115), Y, Z))
    P += axis_train("Y", Y_AXIS, Y, Z, lambda u: (0, u, 115))
    # X axis
    for k, zr in enumerate(X_RAIL_Z):
        P += guide_parts("X", str(k + 1), "Shaft_D20_L540", "BushHousing_X", "PlainBush_D20_L50",
                         (0, BEAM_FRONT, zr), X, NY,
                         [(f"X_Carriage_{k + 1}{j + 1}", (xc + dx, BEAM_FRONT, zr))
                          for j, dx in enumerate((-CARRIAGE_PITCH, CARRIAGE_PITCH))])
    P.append(("XCarriagePlate", "X_CarriagePlate", (xc, XP_BACK, 300), X, Z))
    P.append(("XNutBlock", "X_NutBlock", (xc, GANTRY_Y, 510), X, Z))
    P.append(("NutCartridge_M12", "X_Nut", (xc - 35, GANTRY_Y, 510), X, Z))
    P += axis_train("X", X_AXIS, X, Z, lambda u: (u, GANTRY_Y, 510))
    # Z axis: fixed parts move with the X carriage (offset xc in X)
    P += axis_train("Z", Z_AXIS, Z, NY, lambda u: (xc, Z_SCREW_Y, u))
    for s in (-1, 1):
        side = "L" if s < 0 else "R"
        P.append(("ZCarriageRiser", f"Z_Riser_{side}", (xc + s * Z_RAIL_X, RISER_FRONT, Z_RISER_Z0), X, Z))
        P += guide_parts("Z", side, "Shaft_D16_L300", "BushHousing_Z", "PlainBush_D16_L40",
                         (xc + s * Z_RAIL_X, ZP_BACK, 340 + ZS + dz), Z, Y,
                         [(f"Z_Carriage_{side}{k + 1}", (xc + s * Z_RAIL_X, ZP_BACK, zc))
                          for k, zc in enumerate(Z_CARRIAGE_Z)])
    P.append(("ZPlate", "Z_Plate", (xc, ZP_BACK, 190 + ZS + dz), X, Z))
    P.append(("ZNutBlock", "Z_NutBlock", (xc, Z_SCREW_Y, 400 + ZS + dz), X, Z))
    P.append(("NutCartridge_M12", "Z_Nut", (xc, Z_SCREW_Y, 425 + ZS + dz), (0, 0, -1), Y))
    for k, zc in enumerate(SPINDLE_CLAMP_Z):
        P.append(("SpindleClamp", f"Z_SpindleClamp_{k + 1}", (xc, 0, zc + dz), X, Z))
    P.append(("Spindle_1k5W", "Z_Spindle", (xc, 0, 205 + dz), X, Z))
    # Both captive nuts travel with their cartridge; neither is a ball nut.
    for part, inst, origin, x_dir, z_dir in list(P):
        if part == "NutCartridge_M12":
            for k, u in enumerate((0, 35)):
                o = tuple(origin[i] + u * x_dir[i] for i in range(3))
                P.append(("HexNut_M12", f"{inst}_Hex{k + 1}", o, x_dir, z_dir))
    return P


def location(origin, x_dir, z_dir):
    return bd.Location(bd.Plane(origin=origin, x_dir=x_dir, z_dir=z_dir))


@model
def cnc_router():
    shapes = {name: globals()[fn]().shape for name, fn in PART_MODELS.items()}
    children = []
    for part, inst, origin, x_dir, z_dir in placements():
        s = shapes[part].moved(location(origin, x_dir, z_dir))
        s.label = inst
        children.append(s)
    asm = bd.Compound(children=children, label="CNC_Router_Budget_300")
    bb = asm.bounding_box()
    assert bb.min.Z > -0.01, bb.min.Z
    return asm


if __name__ == "__main__":
    cnc_router()
