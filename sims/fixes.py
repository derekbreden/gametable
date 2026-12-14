"""What spec values would pass the failing checks, found by sweeping one number at a time.
Nothing here changes spec/table.json; it reports."""
import contextlib
import math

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


def fold_sweep():
    rows = []
    seat = gt.ALL_SEATS[0]
    for ang in (135, 140, 145, 150, 155):
        with patched(gt.SV["fold"], "open_angle_deg", ang):
            strips = {(c, p): q1.strip_on_centreline(c, "fold", p, seat) for c in gt.CENTERS for p in ("adult", "child")}
            m = q3.measure("fold", gt.eye(seat, "adult", "fold"))
        rows.append((ang, strips, m))
    return rows


def rise_sweep():
    rows = []
    seat = gt.ALL_SEATS[0]
    for rec in (18, 25, 30, 35, 40):
        with patched(gt.SV["rise"], "recline_deg", rec):
            offs = [q3.measure("rise", gt.eye(seat, p, "rise"))["off"] for p in ("adult", "child", "tall")]
            strip = q1.strip_on_centreline("turn", "rise", "child", seat)
        rows.append((rec, offs, strip))
    return rows


def slab_width_for(clear):
    t = gt.TURN
    er, h = t["edge_radius"], t["cassette"][2] / 2
    r = gt.OW2 - clear
    return 2 * (math.sqrt((r - er) ** 2 - (h - er) ** 2) + er)


def slide_travel_needed():
    seat = gt.ALL_SEATS[0]
    base = gt.SV["slide"]["travel"]
    for extra in range(0, 60):
        with patched(gt.SV["slide"], "travel", base + extra):
            slate = gt.seat_parts(seat, "slide")[2]["slate"]
            vmax = max(seat.local(c)[1] for c in slate.corners() if seat.local(c)[2] > gt.TOP_UNDER - gt.TOP_Z - 1)
        if vmax <= -3:
            return base + extra
    return None


def run():
    R = gt.Results("Fixes")
    tall_knee = A.ANSUR["sitting_knee_height"]["M"][2] + A.SHOE
    need_bottom = tall_knee + q6.OK_MM
    R.add("apron height for 25 mm over a 95th-pct man's knee", "all",
          "apron bottom at z %.0f or higher: apron %.0f mm deep instead of %d (or a %.0f mm lower chair seat)" % (
              need_bottom, gt.TOP_UNDER - need_bottom, gt.T["apron"]["height"], need_bottom - gt.APRON_BOTTOM), "FIX")
    R.add("Rise housing depth for the same knee", "rise",
          "housing bottom at z %.0f or higher: %d mm below the top instead of %d, or move the slot inboard so the housing starts past v = %.0f" % (
              need_bottom, gt.TOP_Z - need_bottom, gt.SV["rise"]["depth_below_top_surface"],
              q6.body("tall")["v_knee"] + 10), "FIX")
    for clear in (3, 5):
        R.add("Turn slab width for %d mm past the opening's walls" % clear, "turn",
              "cassette %.0f mm wide (now %d), a reveal of %.1f mm a side" % (
                  math.floor(slab_width_for(clear)), gt.TURN["cassette"][1], (gt.OPEN["width"] - math.floor(slab_width_for(clear))) / 2), "FIX")
    tn = slide_travel_needed()
    R.add("Slide travel so the tilted slate clears the top's edge", "slide", "travel %s mm (now %d)" % (tn, gt.SV["slide"]["travel"]), "FIX")
    for ang, strips, m in fold_sweep():
        R.add("Fold open angle %d deg" % ang, "fold",
              "hidden strip adult leaf/turn %.0f/%.0f mm, child %.0f/%.0f mm; off-normal %.0f deg, head %.0f deg" % (
                  strips[("leaf", "adult")], strips[("turn", "adult")], strips[("leaf", "child")], strips[("turn", "child")], m["off"], m["head"]),
              "FIX")
    for rec, offs, strip in rise_sweep():
        R.add("Rise recline %d deg" % rec, "rise",
              "off-normal adult %.0f, child %.0f, tall %.0f deg; child's hidden strip (turn) %.0f mm" % (offs[0], offs[1], offs[2], strip), "FIX")
    return R, None


if __name__ == "__main__":
    R, _ = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"])
