"""Bill of materials and cost for one table, for each of the six combinations.

    python3 sims/cost_bom.py          # prints the tables docs/cost.md quotes
    python3 sims/cost_bom.py --figs   # also writes docs/figures/cost-totals.svg

Prices in US dollars as seen on 2026-12-14 (sources in docs/hardware.md and docs/cost.md).
Every line has a low and a high price: low is the cheaper real part that still does the job,
high is the recommended one. ASSUMED marks an estimate with no quoted price behind it.
"""
import sys

from structure_lib import SPEC, CENTERS, SEATS, hbars

T = SPEC["table"]
TOP = T["top"]
C = SPEC["center"]
SV = SPEC["seats"]["variants"]
MM3_PER_BF = 25.4 ** 3 * 144          # one board foot
YIELD = 1.8                           # ASSUMED rough lumber bought per finished volume
RATE = 85.0                           # $/h commissioned joinery, ASSUMED within $40-120 (Angi 2026)

PRICE_BF = {                          # $/board foot
    "12/4": (15.74, 20.99),           # Woodworkers Source premium 12/4, 100+ bf and 1-99 bf
    "8/4": (12.0, 18.0),              # ASSUMED from the $12-20 range for 8/4 FAS
    "5/4": (10.0, 14.0),              # ASSUMED
}


def bf(vol_mm3):
    return vol_mm3 * YIELD / MM3_PER_BF


def wood_lines(center, seat):
    L, W, t = T["length"], T["width"], TOP["thickness"]
    end_rail = (L - C["glass"]["size"][0]) / 2
    leg_len = T["height"] - t + t + 10
    v12 = (2 * L * TOP["stile_width"] * t + 2 * end_rail * TOP["opening"]["width"] * t
           + 4 * T["legs"]["section_top"] ** 2 * leg_len)
    aprons = 2 * (L + W) * T["apron"]["height"] * T["apron"]["thickness"]
    v8 = aprons
    v5 = 0.0
    if center == "leaf":
        lv = C["variants"]["leaf"]["leaves"]
        v5 += lv["count"] * lv["size"][0] * lv["size"][1] * 6        # 6 mm faces on a stable core, both sides
        v5 += 210 * 760 * 20 * 2.5                                     # leaf case, ASSUMED
    else:
        cx, cy, _ = C["variants"]["turn"]["cassette"]
        v8 += cx * cy * 8                                              # 3 mm sawn veneer + edges, resawn
        v5 += 1109 * 1250 * 12 + 2 * 3.1416 * 365 ** 2 / 2 * 6           # guard staves and heads (structure_check)
    if seat == "fold":
        v5 += 6 * 372 * 124 * 20
    elif seat == "rise":
        v5 += 6 * 376 * 30 * 12
    else:
        f, b = SV["slide"]["front"], SV["slide"]["box"]
        v8 += 6 * f[0] * f[1] * f[2]
        v5 += 6 * (2 * b[1] + 2 * b[0]) * b[2] * 12
    out = []
    for grade, v in (("12/4", v12), ("8/4", v8), ("5/4", v5)):
        n = bf(v)
        lo, hi = PRICE_BF[grade]
        out.append(("Wood", "Black walnut %s, %.0f bd ft" % (grade, n), n * lo, n * hi))
    if center == "leaf":
        out.append(("Wood", "Stable core for 3 leaves (cross-banded ply)", 80, 150))   # ASSUMED
    else:
        out.append(("Wood", "Stable core for the Turn face (aluminum honeycomb panel)", 150, 350))  # ASSUMED
    return out


def lines(center, seat):
    r = wood_lines(center, seat)
    r += [
        ("Steel", "40x64x4 tube, ring + braced corners, ~24 ft", 24 * 11.0, 24 * 12.0),   # Speedy Metals
        ("Steel", "60x60x5 leg cores, 4 x 0.6 m", 100, 160),                              # ASSUMED
        ("Steel", "Laser-cut plates and gussets (SendCutSend)", 150, 300),                 # ASSUMED
        ("Steel", "Fasteners, threaded inserts", 80, 120),                                  # ASSUMED
        ("Steel", "Paint or powder coat", 60, 200),                                         # ASSUMED
        ("Steel", "Leveling feet, 4", 4 * 15.0, 4 * 24.25),                              # JW Winco / 80/20
        ("Bronze", "Trim line, 4 sabots, pulls (commissioned)", 600, 1200),                 # ASSUMED
        ("Glass", "Display-grade AG low-iron tempered glass, 1236x706, 8 mm", 400, 900),   # ASSUMED quote
        ("Displays", "Center: LG 55-in OLED (C5 low, C6 high)", 1036.90, 1799.99),
        ("Displays", "Touch: 55-in PCAP foil (generic low, Visual Planet quote high)", 150, 1500),  # high ASSUMED
        ("Electronics", "Center computer (mini PC low, Minisforum AI X1 Pro high)", 350, 743),      # low ASSUMED
        ("Electronics", "Raspberry Pi 5 4 GB x 6 with power, card, cooler", 6 * 95, 6 * 135),
        ("Electronics", "Ethernet switch, USB-C PD boards, cables, connectors", 250, 450),  # ASSUMED
        ("Electronics", "Sound: Fosi TB10D, 4 exciters, 1 bass shaker", 59.99 + 4 * 14.29 + 58.60, 79.99 + 4 * 14.29 + 79.99),
        ("Power", "Flat LiFePO4 pack, 1.15 kWh: 60 cells, BMS, steel case", 300, 500),       # ASSUMED
        ("Power", "300 W pure-sine inverter for the OLED", 100, 200),                     # ASSUMED
        ("Power", "Battery charger", 60, 120),                                            # ASSUMED
        ("Finish", "Oil and varnish, abrasives", 150, 300),                                 # ASSUMED
    ]
    if center == "leaf":
        r += [
            ("Steel", "Glass seat angle and display tray", 100, 200),                       # ASSUMED
        ]
        hours = 35
    else:
        r += [
            ("Mechanisms", "Turn: 2 igubal EFOM-25 bearings", 2 * 21.51, 2 * 21.51),
            ("Mechanisms", "Turn: rotary damper(s)", 50, 180),                              # ACE FDT, ASSUMED USD
            ("Mechanisms", "Turn: 4 index plungers (GN 617 low, Kipp high)", 4 * 13.99, 4 * 137.0),
            ("Mechanisms", "Turn: trunnion shafts, machined", 100, 300),                    # ASSUMED
            ("Steel", "Turn: aluminum cassette", 200, 400),                                    # ASSUMED
            ("Bronze", "Turn: guard's three bands and six lugs", 150, 300),                    # ASSUMED
            ("Bronze", "Turn: two latch levers", 150, 300),                                 # ASSUMED
        ]
        hours = 55 + 14                # + coopering the guard: 17 staves, heads, bands (ASSUMED)
    if seat == "fold":
        r += [
            ("Displays", "Seat: DFRobot 14-in 3840x1100 touch bar x 6", 6 * 236.99, 6 * 249.0),
            ("Mechanisms", "Fold: 2 Southco E6 torque hinges + stop, x 6", 6 * (2 * 69.20 + 10), 6 * (2 * 69.20 + 25)),
        ]
        hours += 6 * 7
    elif seat == "rise":
        r += [
            ("Displays", "Seat: DFRobot 14-in 3840x1100 touch bar x 6", 6 * 236.99, 6 * 249.0),
            ("Mechanisms", "Rise: Actuonix L16-140, guides, tilt link, driver, x 6", 6 * (62.99 + 60), 6 * (88.05 + 110)),
        ]
        hours += 6 * 5
    else:
        r += [
            ("Displays", "Seat: 13-in slate x 6 (Waveshare 13.3 low, 12.7-in tablet high)", 6 * 172.99, 6 * 389.99),
            ("Mechanisms", "Slide: runners + tilting cradle, x 6", 6 * (25.99 + 25), 6 * (54.95 + 45)),
        ]
        hours += 6 * 9
    r.append(("Displays", "3M ALCF privacy film, 10-sheet kit", 1006.61, 1006.61))
    hours += 110
    r.append(("Labor", "Commissioned joinery and finishing, %d h at $%.0f" % (hours, RATE), hours * RATE * 0.8, hours * RATE * 1.2))
    return r, hours


def main(figs):
    totals = {}
    for cen in CENTERS:
        for seat in SEATS:
            r, hours = lines(cen, seat)
            lo = sum(x[2] for x in r)
            hi = sum(x[3] for x in r)
            cats = {}
            for cat, _, a, b in r:
                cats[cat] = cats.get(cat, 0) + (a + b) / 2
            totals[(cen, seat)] = (lo, hi, cats, r, hours)
    # Full list for one combination.
    r = totals[("leaf", "fold")][3]
    print("## Lines, Leaf + Fold")
    for cat, n, a, b in r:
        print("| %s | %s | %s | %s |" % (cat, n, "{:,.0f}".format(a), "{:,.0f}".format(b)))
    print("\n## Totals")
    for (cen, seat), (lo, hi, cats, r, hours) in totals.items():
        print("| %s + %s | %s | %s | %d h |" % (cen, seat, "{:,.0f}".format(lo), "{:,.0f}".format(hi), hours))
    print("\n## By category, mid price, per combination")
    keys = ["Labor", "Displays", "Electronics", "Wood", "Mechanisms", "Steel", "Bronze", "Glass", "Power", "Finish", "Hardware"]
    for k, v in totals.items():
        print(k, {c: round(v[2].get(c, 0)) for c in keys})
    print("\n## Variant-only lines (mid)")
    for k, v in totals.items():
        print(k, round((v[0] + v[1]) / 2))
    if figs:
        rows = [("%s center, %s seats" % (c.capitalize(), s), totals[(c, s)][2]) for c in CENTERS for s in SEATS]
        hbars("cost-totals.svg", "What one table costs, by what the money buys",
              "US dollars at the midpoint of each line's low and high estimate, December 2026. Estimates, not quotes.",
              rows, "", fmt="money", stacked_keys=["Labor", "Displays", "Electronics", "Wood", "Mechanisms", "Steel",
                                                  "Bronze", "Glass", "Power", "Finish"],
              label_w=250, width=1300)


if __name__ == "__main__":
    main("--figs" in sys.argv)
