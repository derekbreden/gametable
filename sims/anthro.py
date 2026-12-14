"""Published body dimensions and ergonomic thresholds, each with its source.

Body dimensions: ANSUR II (2012 survey of U.S. Army personnel), as tabulated in inches by the
NC State Ergonomics Center, "Anthropometric Data for U.S. Adults" (11/2024), citing Gordon et al.
(2014), 2012 Anthropometric Survey of U.S. Army Personnel: Methods and Summary Statistics
(NATICK/TR-15/007).
  https://ergocenter.ncsu.edu/wp-content/uploads/sites/358/2026/02/01-Anthropometry-Summary-Tables.pdf
  https://apps.dtic.mil/sti/pdfs/ADA611869.pdf
Values are unclothed and unshod; SHOE adds a heel where the check needs one.
"""

IN = 25.4
SOURCE_ANSUR = "https://ergocenter.ncsu.edu/wp-content/uploads/sites/358/2026/02/01-Anthropometry-Summary-Tables.pdf"

# key: (row in the table, men 5/50/95, women 5/50/95), inches
_TABLE = {
    "eye_height": (2, (60.47, 64.57, 69.02), (55.94, 59.72, 64.02)),
    "shoulder_height": (3, (52.72, 56.65, 60.87), (48.90, 52.44, 56.46)),
    "hip_height": (5, (32.44, 35.39, 38.78), (30.47, 33.23, 36.18)),
    "sitting_eye_height": (9, (29.53, 31.65, 33.86), (27.48, 29.45, 31.46)),
    "sitting_shoulder_height": (10, (21.73, 23.74, 25.71), (20.28, 22.20, 23.98)),
    "thigh_clearance": (12, (6.18, 7.09, 8.15), (5.71, 6.57, 7.52)),
    "buttock_knee_length": (13, (22.40, 24.29, 26.34), (21.30, 23.19, 25.43)),
    "sitting_knee_height": (15, (20.04, 21.77, 23.70), (18.46, 20.08, 21.93)),
    "popliteal_height": (16, (15.35, 16.93, 18.54), (13.78, 15.24, 16.85)),
    "shoulder_breadth_bideltoid": (17, (18.07, 20.04, 22.32), (15.98, 17.72, 19.65)),
    "shoulder_breadth_biacromial": (18, (15.12, 16.34, 17.60), (13.19, 14.37, 15.59)),
    "hip_breadth": (19, (12.13, 13.54, 15.24), (12.24, 13.90, 15.75)),
    "abdominal_depth": (21, (7.87, 9.88, 12.60), (7.24, 8.94, 11.22)),
    "upper_limb_length": (24, (28.50, 30.94, 33.58), (26.10, 28.35, 30.91)),
    "forward_grip_reach": (36, (27.05, 29.76, 32.72), (24.53, 27.20, 30.12)),
}

ANSUR = {k: {"row": r, "M": [x * IN for x in m], "F": [x * IN for x in f]} for k, (r, m, f) in _TABLE.items()}

SHOE = 25  # ASSUMED heel allowance for a man's shoe, mm

# ------------------------------------------------------------ thresholds and their sources

SRC = {
    "ansur": SOURCE_ANSUR,
    "osha_monitor": "https://www.osha.gov/etools/computer-workstations/components/monitors",
    "iso11226": "https://www.iso.org/standard/25573.html",
    "iso11226_bands": "https://occup-med.biomedcentral.com/articles/10.1186/s12995-020-00286-9/tables/2",
    "char_height": "https://www.taylorfrancis.com/books/e/9781315098128/chapters/10.1201/b22361-52",
    "fhwa_16arcmin": "https://www.fhwa.dot.gov/publications/research/safety/98057/ch03.cfm",
    "nkba": "https://kb.nkba.org/uploads/2022/05/Kitchen-Planning-Guidelines.pdf",
}

# OSHA eTool, monitors: centre of the screen 15-20 deg below horizontal eye level with the head
# upright; whole screen never more than 60 deg below; viewing distance 20-40 in (500-1000 mm).
NEUTRAL_GAZE_DOWN = 17.5
MAX_GAZE_DOWN = 60
VIEW_DIST_MIN = 500
# ISO 11226: head inclination 0-25 deg acceptable for long holds; 25-85 deg only for short holds.
HEAD_OK = 25
# Character height: 16 arc-minutes minimum, 20-22 preferred (ANSI/HFES 100-2007, as quoted in the
# handbook chapter above; 16' also in FHWA's guidance).
CHAR_MIN_ARCMIN = 16
CHAR_PREF_ARCMIN = 20
# NKBA Kitchen Planning Guidelines: 24 in of table edge per diner at a 30 in table; from table edge
# to a wall or obstruction 32 in if nobody passes, 36 in to edge past a seated diner, 44 in to walk past.
PLACE_WIDTH = 24 * IN
EDGE_NO_TRAFFIC = 32 * IN
EDGE_EDGE_PAST = 36 * IN
EDGE_WALK_PAST = 44 * IN
