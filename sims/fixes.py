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


def run():
    R = gt.Results("Fixes")
    b = apron_needed()
    R.add("apron underside for 25 mm over a 95th-pct man's knee", "all",
          "z %d: apron %d deep instead of %d, or chairs %d mm lower" % (b, gt.TOP_UNDER - b, gt.T["apron"]["height"], b - gt.APRON_BOTTOM), "FIX")
    vc = rise_slot_needed()
    R.add("Rise slot so its well clears a 95th-pct man's knee by 25", "rise",
          "slot centre %s mm in (now %d); the outer board is %d wide" % (vc, gt.SV["rise"]["slot_center_v"], gt.T["top"]["stile_board_widths"][0]), "FIX")
    for rec in (32, 36, 40, 44):
        with patched(gt.SV["rise"], "recline_deg", rec):
            seat = gt.ALL_SEATS[0]
            st = q1.strip_on_centreline("leaf", "rise", "adult", seat)
            st_t = q1.strip_on_centreline("turn", "rise", "adult", seat)
            offs = [q3.measure("rise", gt.eye(seat, p, "rise"))["off"] for p in ("adult", "child", "tall")]
            vis = min(q3.own_visible("rise", p) for p in ("adult", "child", "tall"))
        R.add("Rise recline %d deg" % rec, "rise",
              "spec adult loses %.0f mm with Leaf, %.0f with Turn; bar read %.0f/%.0f/%.0f deg off (adult/child/tall); own bar %.0f%% in view" % (
                  st, st_t, offs[0], offs[1], offs[2], 100 * vis), "FIX")
    for ang in (150, 160, 170):
        with patched(gt.SV["fold"], "open_angle_deg", ang):
            seat = gt.ALL_SEATS[0]
            st = q1.strip_on_centreline("leaf", "fold", "adult", seat)
            m = q3.measure("fold", gt.eye(seat, "adult", "fold"))
        R.add("Fold open %d deg with Leaf" % ang, "leaf-fold", "spec adult loses %.0f mm; reads the bar %.0f deg off its normal" % (st, m["off"]), "FIX")
    return R, None


if __name__ == "__main__":
    R, _ = run()
    for r in R.rows:
        print(r["variant"], "|", r["check"], "|", r["value"])
