"""Values that would pass the checks still failing, found by sweeping one number at a time.
Nothing here changes spec/table.json; it reports."""
import contextlib

import anthro as A
import gt
import q1_own_view as q1
import q3_reading as q3
import q6_knees as q6


@contextlib.contextmanager
def patched(d, key, value):
    old = d[key]
    d[key] = value
    try:
        yield
    finally:
        d[key] = old


def apron_needed():
    for bottom in range(int(gt.APRON_BOTTOM), 720):
        c = q6.clearance(q6.body("tall"), gt.APRON_OUT_V, gt.APRON_OUT_V + gt.T["apron"]["thickness"], bottom)
        if c is not None and c >= q6.OK_MM:
            return bottom


def rise_travel_needed():
    base = gt.SV["rise"]["travel"]
    for t in range(base, base + 40):
        with patched(gt.SV["rise"], "travel", t):
            if min(q3.own_visible("rise", p) for p in ("adult", "child", "tall")) >= 0.999:
                return t


def rise_slot_needed():
    base = gt.SV["rise"]["slot_center_v"]
    for vc in range(base, base + 120):
        with patched(gt.SV["rise"], "slot_center_v", vc):
            worst = None
            for name, v0, v1, zb in q6.elements("rise", False)[1:]:
                c = q6.clearance(q6.body("tall"), v0, v1, zb)
                worst = c if worst is None or (c is not None and c < worst) else worst
            if worst is None or worst >= q6.OK_MM:
                return vc


def lip_chamfer_needed(person, variant, target):
    """45-degree chamfer on the well's long lip so the lip hides at most `target` mm (analytic: the
    sightline then grazes the chamfer's lower corner)."""
    seat = gt.ALL_SEATS[0]
    e = gt.eye(seat, person, variant)
    _, ev, ew = seat.local(e)
    lip_v = gt.W2 - gt.OW2
    depth = gt.LEAF["well_depth"]
    for c10 in range(0, depth * 10):
        c = c10 / 10
        corner_w = -c
        slope = (ew - corner_w) / (lip_v - ev)
        hidden_to = lip_v + (depth - c) / slope
        if hidden_to - (gt.W2 - gt.AW2) <= target:
            return c
    return None


def run():
    R = gt.Results("Fixes")
    b = apron_needed()
    R.add("apron underside for 25 mm over a 95th-pct man's knee", "all",
          "z %d: apron %d deep instead of %d, or chairs %d mm lower" % (b, gt.TOP_UNDER - b, gt.T["apron"]["height"], b - gt.APRON_BOTTOM), "FIX")
    R.add("Rise travel so the whole lit bar clears the slot", "rise", "travel %s (now %d)" % (rise_travel_needed(), gt.SV["rise"]["travel"]), "FIX")
    vc = rise_slot_needed()
    R.add("Rise slot position so the lift clears a 95th-pct man's knee by 25", "rise",
          "slot centre %s mm in from the edge (now %d); the scene keeps the slot inside one 165 mm board, so past 147 it crosses a glue line" % (
              vc, gt.SV["rise"]["slot_center_v"]), "FIX")
    for ang in (150, 160, 170):
        with patched(gt.SV["fold"], "open_angle_deg", ang):
            seat = gt.ALL_SEATS[0]
            st = q1.strip_on_centreline("leaf", "fold", "adult", seat)
            m = q3.measure("fold", gt.eye(seat, "adult", "fold"))
        R.add("Fold open %d deg with Leaf" % ang, "leaf-fold", "spec adult loses %.0f mm; reads the bar %.0f deg off its normal" % (st, m["off"]), "FIX")
    for person, variant in (("adult", "slide"), ("child", "slide"), ("adult", "rise")):
        c = lip_chamfer_needed(person, variant, 10)
        R.add("45-deg chamfer on the well's long lips for <= 10 mm hidden, %s, %s" % (gt.PEOPLE[person]["label"], variant), "leaf",
              "%s mm" % (c if c is not None else "no chamfer suffices"), "FIX")
    return R, None


if __name__ == "__main__":
    R, _ = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"])
