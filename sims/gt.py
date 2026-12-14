"""Shared geometry for the ergonomics checks.

Every table dimension comes from spec/table.json. Body dimensions come from
anthro.py, where each is cited. Anything this file adds that is in neither is a
modelling assumption and is named ASSUMED below.
"""
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = json.load(open(os.path.join(ROOT, "spec", "table.json")))
FIG_DIR = os.path.join(ROOT, "docs", "figures")

CENTERS = ("leaf", "turn")
SEATS_V = ("fold", "rise", "slide")
COMBOS = [(c, s) for c in CENTERS for s in SEATS_V]

# ---------------------------------------------------------------- vectors

def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def norm(a): return math.sqrt(dot(a, a))
def unit(a):
    n = norm(a)
    return (a[0] / n, a[1] / n, a[2] / n)
def lin(*terms):
    """lin((k, v), (k, v), ...) -> sum k*v"""
    out = (0.0, 0.0, 0.0)
    for k, v in terms:
        out = add(out, mul(v, k))
    return out


class Box:
    """Oriented box: center, three unit axes, three half sizes."""

    def __init__(self, center, axes, half, name=""):
        self.c, self.ax, self.h, self.name = center, axes, half, name
        ext = [sum(abs(axes[i][k]) * half[i] for i in range(3)) for k in range(3)]
        self.lo = [center[k] - ext[k] for k in range(3)]
        self.hi = [center[k] + ext[k] for k in range(3)]

    @classmethod
    def frame(cls, origin, axes, ranges, name=""):
        c = origin
        for a, (r0, r1) in zip(axes, ranges):
            c = add(c, mul(a, (r0 + r1) / 2))
        return cls(c, axes, [(r1 - r0) / 2 for r0, r1 in ranges], name)

    def hit(self, p0, p1):
        """True if the open segment p0-p1 passes through the box's interior."""
        for k in range(3):
            if max(p0[k], p1[k]) <= self.lo[k] or min(p0[k], p1[k]) >= self.hi[k]:
                return False
        d, o = sub(p1, p0), sub(p0, self.c)
        t0, t1 = 0.0, 1.0
        for a, h in zip(self.ax, self.h):
            oo, dd = dot(o, a), dot(d, a)
            if abs(dd) < 1e-12:
                if abs(oo) >= h:
                    return False
                continue
            ta, tb = (-h - oo) / dd, (h - oo) / dd
            if ta > tb:
                ta, tb = tb, ta
            t0, t1 = max(t0, ta), min(t1, tb)
            if t0 >= t1:
                return False
        return True

    def corners(self):
        out = []
        for i in (-1, 1):
            for j in (-1, 1):
                for k in (-1, 1):
                    out.append(lin((1, self.c), (i * self.h[0], self.ax[0]),
                                   (j * self.h[1], self.ax[1]), (k * self.h[2], self.ax[2])))
        return out


class Rect:
    """A lit area: center, right axis, up axis, normal, half sizes."""

    def __init__(self, center, right, up, half_r, half_u):
        self.c, self.r, self.u = center, right, up
        self.n = unit((right[1] * up[2] - right[2] * up[1],
                       right[2] * up[0] - right[0] * up[2],
                       right[0] * up[1] - right[1] * up[0]))
        self.hr, self.hu = half_r, half_u

    def grid(self, nr, nu):
        pts = []
        for i in range(nr):
            for j in range(nu):
                a = -self.hr + (i + 0.5) * 2 * self.hr / nr
                b = -self.hu + (j + 0.5) * 2 * self.hu / nu
                pts.append(lin((1, self.c), (a, self.r), (b, self.u)))
        return pts


def hit_any(boxes, p0, p1):
    for b in boxes:
        if b.hit(p0, p1):
            return b
    return None

# ---------------------------------------------------------------- table

T = SPEC["table"]
TOP_Z = T["height"]
TOP_UNDER = TOP_Z - T["top"]["thickness"]
L2, W2 = T["length"] / 2, T["width"] / 2
OPEN = T["top"]["opening"]
OL2, OW2 = OPEN["length"] / 2, OPEN["width"] / 2
ACTIVE = SPEC["center"]["display"]["active"]
AL2, AW2 = ACTIVE[0] / 2, ACTIVE[1] / 2
PIX_PITCH = ACTIVE[0] / SPEC["center"]["display"]["pixels"][0]
APRON_OUT_V = T["legs"]["inset_from_top_edge"] + T["apron"]["setback_from_leg_face"]
APRON_BOTTOM = TOP_UNDER - T["apron"]["height"]
LEG = T["legs"]
LEAF = SPEC["center"]["variants"]["leaf"]
TURN = SPEC["center"]["variants"]["turn"]
SV = SPEC["seats"]["variants"]
DISP = SPEC["seats"]["displays"]
CHAIR = SPEC["chairs"]
ROOM = SPEC["room"]

X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)


def glass_z(center):
    """Height of the center screen's image plane (top of its cover glass)."""
    return TOP_Z - LEAF["well_depth"] if center == "leaf" else TOP_Z


def center_lit(center):
    return Rect((0.0, 0.0, glass_z(center)), X, Y, AL2, AW2)


def top_boxes(center):
    """The top's four frame members (corner radius ignored), and the leaf well's ledge."""
    z = (TOP_UNDER, TOP_Z)
    boxes = [
        Box.frame((0, 0, 0), (X, Y, Z), [(-L2, L2), (OW2, W2), z], "stile_north"),
        Box.frame((0, 0, 0), (X, Y, Z), [(-L2, L2), (-W2, -OW2), z], "stile_south"),
        Box.frame((0, 0, 0), (X, Y, Z), [(OL2, L2), (-OW2, OW2), z], "end_rail_east"),
        Box.frame((0, 0, 0), (X, Y, Z), [(-L2, -OL2), (-OW2, OW2), z], "end_rail_west"),
    ]
    if center == "leaf":
        lw, lt = LEAF["ledge"]["width"], LEAF["ledge"]["thickness"]
        gz = glass_z(center)
        lz = (gz, gz + lt)
        boxes += [
            Box.frame((0, 0, 0), (X, Y, Z), [(-OL2, OL2), (OW2 - lw, OW2), lz], "ledge_n"),
            Box.frame((0, 0, 0), (X, Y, Z), [(-OL2, OL2), (-OW2, -OW2 + lw), lz], "ledge_s"),
            Box.frame((0, 0, 0), (X, Y, Z), [(OL2 - lw, OL2), (-OW2, OW2), lz], "ledge_e"),
            Box.frame((0, 0, 0), (X, Y, Z), [(-OL2, -OL2 + lw), (-OW2, OW2), lz], "ledge_w"),
        ]
    return boxes

# ---------------------------------------------------------------- seats

SEATS = SPEC["seats"]["positions"]


class Seat:
    def __init__(self, s):
        self.id, self.name = s["id"], s["name"]
        ax, ay = s["at"]
        ix, iy = s["in"]
        self.o = (ax, ay, TOP_Z)
        self.IN = (ix, iy, 0.0)
        self.R = (iy, -ix, 0.0)          # the sitter's right
        self.long = abs(iy) > 0.5
        # distance from this edge to the lit area's near edge, measured inboard
        self.lit_near_v = (W2 - AW2) if self.long else (L2 - AL2)
        self.lit_far_v = (W2 + AW2) if self.long else (L2 + AL2)

    def w(self, u, v, wz):
        return lin((1, self.o), (u, self.R), (v, self.IN), (wz, Z))

    def vw(self, dv, dw):
        """A direction given in the seat's (v, w) section plane."""
        return lin((dv, self.IN), (dw, Z))

    def local(self, p):
        d = sub(p, self.o)
        return dot(d, self.R), dot(d, self.IN), d[2]


ALL_SEATS = [Seat(s) for s in SEATS]


# Placements below follow the scene's construction (model/gametable/geometry/seats.py) where the
# spec leaves them open.

def _rot(seat, piv, S, N, a_rng, b_rng, u_rng, name):
    return Box.frame(piv, (seat.R, S, N), [u_rng, a_rng, b_rng], name)


def seat_parts(seat, variant, travel=1.0):
    """Deployed seat screen: (boxes, lit Rect, extras)."""
    a = None
    if variant == "fold":
        f = SV["fold"]
        lu, lv, lt = f["lid"]
        rh = f["hinge"]["diameter"] / 2
        v0, v1 = f["near_edge_v"], f["near_edge_v"] + lv
        va, wa = v1 + rh + 0.5, -rh                    # hinge axis, knuckle tangent to the top
        th = math.radians(f["open_angle_deg"] * travel)
        hinge = seat.w(0, va, wa)
        S = seat.vw(-math.cos(th), math.sin(th))       # hinge -> free edge
        N = seat.vw(-math.sin(th), -math.cos(th))      # screen face normal
        a0, a1 = va - v1, va - v0
        b0, b1 = wa, wa + lt                           # from the lid's top face to its inner face
        box = Box.frame(hinge, (seat.R, S, N), [(-lu / 2, lu / 2), (a0, a1), (b0, b1)], "fold_lid")
        a = DISP["bar"]["active"]
        lit = Rect(lin((1, hinge), ((a0 + a1) / 2, S), (b1 + 0.5, N)), seat.R, S, a[0] / 2, a[1] / 2)
        return [box], lit, {"pivot": hinge, "S": S, "N": N}
    if variant == "rise":
        r = SV["rise"]
        su, sv = r["slot"]
        vc, cap = r["slot_center_v"], r["cap_thickness"]
        g = DISP["bar"]["glass"]
        v_glass = vc - sv / 2 + 3                      # the glass's front face
        lift = r["travel"] * travel
        phi = math.radians(r["recline_deg"] * travel)
        wp = -r["depth_below_top_surface"] + lift      # tilt pivot rides up with the lift
        piv = seat.w(0, v_glass, wp)
        S = seat.vw(math.sin(phi), math.cos(phi))
        N = seat.vw(-math.cos(phi), math.sin(phi))
        # offsets from the pivot in the panel's own (s up, n toward the sitter)
        top = lift - cap - wp                         # cap's underside, from the pivot
        cap_box = Box.frame(piv, (seat.R, S, N), [(-su / 2 + 1, su / 2 - 1), (top, top + cap), (-(vc + sv / 2 - 1 - v_glass), v_glass - (vc - sv / 2 + 1))], "rise_cap")
        glass_c = top - 3 - g[1] / 2
        panel = Box.frame(piv, (seat.R, S, N), [(-su / 2 + 3, su / 2 - 3), (glass_c - g[1] / 2, top), (-(vc + 3 - v_glass), 0)], "rise_panel")
        a = DISP["bar"]["active"]
        lit = Rect(lin((1, piv), (glass_c, S), (0.5, N)), seat.R, S, a[0] / 2, a[1] / 2)
        return [cap_box, panel], lit, {"pivot": piv, "S": S, "N": N}
    if variant == "slide":
        d = SV["slide"]
        fu, fh, ft = d["front"]
        bu, bv, bh = d["box"]
        reveal, floor, wall = 2.0, 6.0, 10.0
        vf = APRON_OUT_V - d["travel"] * travel        # outer face of the drawer front
        zf1 = TOP_UNDER - reveal
        zf0 = zf1 - fh
        zb0 = zf1 - bh                                 # the box hangs from the top of the front
        wz = lambda z: z - TOP_Z
        F = (seat.R, seat.IN, Z)
        boxes = [
            Box.frame(seat.o, F, [(-fu / 2, fu / 2), (vf, vf + ft), (wz(zf0), wz(zf1))], "slide_front"),
            Box.frame(seat.o, F, [(-bu / 2, bu / 2), (vf + ft, vf + bv), (wz(zb0), wz(zb0 + floor))], "slide_floor"),
            Box.frame(seat.o, F, [(-bu / 2, -bu / 2 + wall), (vf + ft, vf + bv), (wz(zb0), wz(zf1))], "slide_side_l"),
            Box.frame(seat.o, F, [(bu / 2 - wall, bu / 2), (vf + ft, vf + bv), (wz(zb0), wz(zf1))], "slide_side_r"),
        ]
        sg = DISP["slate"]["glass"]
        st = DISP["slate"]["thickness"]
        a = DISP["slate"]["active"]
        tilt = math.radians(d["tilt_deg"] * travel)
        piv = seat.w(0, vf + ft + 3, wz(zb0 + floor + 1.6))   # near edge, on the felt
        S = seat.vw(math.cos(tilt), math.sin(tilt))
        N = seat.vw(-math.sin(tilt), math.cos(tilt))
        slate = Box.frame(piv, (seat.R, S, N), [(-sg[0] / 2, sg[0] / 2), (0, sg[1]), (0, st)], "slate")
        boxes.append(slate)
        lit = Rect(lin((1, piv), (sg[1] / 2, S), (st + 0.5, N)), seat.R, S, a[0] / 2, a[1] / 2)
        return boxes, lit, {"pivot": piv, "S": S, "N": N, "vf": vf, "slate": slate}
    raise ValueError(variant)


def scene_boxes(center, variant, travel=1.0):
    boxes = list(top_boxes(center))
    for s in ALL_SEATS:
        boxes += seat_parts(s, variant, travel)[0]
    return boxes

# ---------------------------------------------------------------- people

import anthro  # noqa: E402

SEAT_H = CHAIR["seat_height"]
EYE = SPEC["people"]["eye"]
SHOULDER_BEHIND_EYE = 80       # ASSUMED: acromion sits ~80 mm behind the eye when upright
SLIDE_SIT_BACK = 200           # docs/design.md: with Slide out "the player sits back 200 mm"


def people():
    """The three people every check uses. Heights are absolute z in mm."""
    A = anthro.ANSUR
    adult_eye = SPEC["people"]["eye"]["z"]
    child_eye = SPEC["people"]["child_eye_z"]
    k = (child_eye - SEAT_H) / (adult_eye - SEAT_H)    # ASSUMED: child = spec adult scaled by sitting eye height
    f = lambda key: A[key]["F"][1]
    m95 = lambda key: A[key]["M"][2]
    return {
        "adult": dict(label="spec adult", eye_z=adult_eye,
                      shoulder_sit=f("sitting_shoulder_height"), limb=f("upper_limb_length"),
                      biacromial=f("shoulder_breadth_biacromial"),
                      stand_eye=f("eye_height"), stand_shoulder=f("shoulder_height"), hip=f("hip_height"),
                      note="eye from the spec (733 above the seat, near a median woman's 748); body a median woman"),
        "child": dict(label="child", eye_z=child_eye,
                      shoulder_sit=k * f("sitting_shoulder_height"), limb=k * f("upper_limb_length"),
                      biacromial=k * f("shoulder_breadth_biacromial"),
                      stand_eye=k * f("eye_height"), stand_shoulder=k * f("shoulder_height"), hip=k * f("hip_height"),
                      note="eye from the spec; body a median woman scaled by %.2f" % k),
        "tall": dict(label="tall adult", eye_z=SEAT_H + m95("sitting_eye_height"),
                     shoulder_sit=m95("sitting_shoulder_height"), limb=m95("upper_limb_length"),
                     biacromial=m95("shoulder_breadth_biacromial"),
                     stand_eye=m95("eye_height"), stand_shoulder=m95("shoulder_height"), hip=m95("hip_height"),
                     note="95th-percentile man"),
    }


PEOPLE = people()


def eye(seat, person, variant=None, back=0.0):
    setback = EYE["outside_edge"] + back + (SLIDE_SIT_BACK if variant == "slide" else 0)
    return seat.w(0, -setback, PEOPLE[person]["eye_z"] - TOP_Z)


STAND_BEHIND_CHAIR = CHAIR["seated_center_outside_edge"] + CHAIR["seat"][1] / 2 + 250  # ASSUMED 250 mm behind the chair's back edge


def standing_eye(seat, z):
    return seat.w(0, -STAND_BEHIND_CHAIR, z - TOP_Z)

# ---------------------------------------------------------------- results

class Results:
    def __init__(self, q):
        self.q, self.rows = q, []

    def add(self, check, variant, value, status, note=""):
        self.rows.append(dict(q=self.q, check=check, variant=variant, value=value, status=status, note=note))


def status(value, pass_if, marginal_if=None):
    if pass_if(value):
        return "PASS"
    if marginal_if and marginal_if(value):
        return "MARGINAL"
    return "FAIL"


def deg(r): return math.degrees(r)


# Results the lead has accepted as part of the design, each with its reason. A check that would
# otherwise be MARGINAL or FAIL reports ACCEPTED and does not fail the run.
ACCEPTED = {
    "child": "a child sits on a booster to see past Fold and Rise",
    "neck": "any screen at table height is read with the head bowed; fine for glances, not for long reading",
    "dock": "the Slide drawer is a dock: the slate lifts out and is held",
    "door": "daylight from the north door is the room's, handled with a sheer curtain",
    "walkway": "the ends leave room to edge past a seated diner, not to walk behind one",
    "standing": "a neighbour who stands up can glance at the near end of your screen",
}


def accept(st, key):
    return ("ACCEPTED", ACCEPTED[key]) if st != "PASS" else (st, "")
