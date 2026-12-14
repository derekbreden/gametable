"""Rerun every ergonomics check, print the results, write the figures in docs/figures/.
Exits 1 if any check fails. Python 3 standard library only.

    python3 sims/run_all.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fixes  # noqa: E402
import q1_own_view  # noqa: E402
import q2_privacy  # noqa: E402
import q3_reading  # noqa: E402
import q4_reach  # noqa: E402
import q5_center_reading  # noqa: E402
import q6_knees  # noqa: E402
import q7_glare  # noqa: E402
import q8_seating  # noqa: E402

MODULES = [q1_own_view, q2_privacy, q3_reading, q4_reach, q5_center_reading, q6_knees, q7_glare, q8_seating, fixes]


def main():
    t0 = time.time()
    rows = []
    for m in MODULES:
        R, _ = m.run()
        rows += R.rows
    q = None
    for r in rows:
        if r["q"] != q:
            q = r["q"]
            print("\n== %s" % q)
        print("  %-9s %-10s %-58s %s" % (r["status"], r["variant"], r["check"], r["value"]))
        if r["note"] and r["status"] in ("FAIL", "MARGINAL"):
            print("  %-9s %-10s   note: %s" % ("", "", r["note"]))
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print("\n%s  (%.0f s; figures in docs/figures/)" % ("  ".join("%s %d" % kv for kv in sorted(counts.items())), time.time() - t0))
    return 1 if counts.get("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
