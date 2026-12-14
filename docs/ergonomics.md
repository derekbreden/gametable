# Ergonomics

The table checked with ray and plane geometry against published body sizes. Every number below
comes from [`spec/table.json`](../spec/table.json) and the scripts in [`sims/`](../sims/), which
draw every figure on this page:

```sh
python3 sims/run_all.py      # about 10 s, standard library only; exits 1 while any check fails
```

## Summary

**PASS** meets the stated threshold, **MARG** (marginal) is within a few millimetres or degrees of
it, **FAIL** misses it. A dash means the check does not apply to that combination.

| Check | Leaf + Fold | Leaf + Rise | Leaf + Slide | Turn + Fold | Turn + Rise | Turn + Slide |
| --- | --- | --- | --- | --- | --- | --- |
| [1](#1-own-view) Center screen hidden from your own eye, spec adult (≤ 10 mm) | **FAIL** 42 mm | **MARG** 15 mm | **FAIL** 27 mm | **PASS** 10 mm | **PASS** 0 | **PASS** 0 |
| [1](#1-own-view) Same, child | **FAIL** 152 mm | **FAIL** 99 mm | **FAIL** 45 mm | **FAIL** 98 mm | **FAIL** 50 mm | **PASS** 0 |
| [2](#2-privacy) Anyone else seated reads your screen | **PASS** nobody | **PASS** | **PASS** | **PASS** nobody | **PASS** | **PASS** |
| [2](#2-privacy) Anyone standing behind a chair reads it | **MARG** tall neighbour, 8 % | **MARG** 33° | **MARG** 33° | **MARG** tall neighbour, 8 % | **MARG** 33° | **MARG** 33° |
| [3](#3-reading-your-own-screen) Own screen, angle off its normal (≤ 20°) | **PASS** 1° | **FAIL** 32° | **MARG** 16° | **PASS** 1° | **FAIL** 32° | **MARG** 16° |
| [3](#3-reading-your-own-screen) Own screen, head tilt needed (≤ 25°) | **MARG** 27° | **FAIL** 32° | **FAIL** 40° | **MARG** 27° | **FAIL** 32° | **FAIL** 40° |
| [3](#3-reading-your-own-screen) Own screen, distance (≥ 500 mm) | **MARG** 530 | **MARG** 486 | **MARG** 588 | **MARG** 530 | **MARG** 486 | **MARG** 588 |
| [4](#4-reach) "Each seat touches about two fifths" | **FAIL** 25 % leaning | **FAIL** | **FAIL** | **FAIL** 26 % leaning | **FAIL** | **FAIL** |
| [5](#5-reading-the-center) "Seen 40° to 70° off straight-on" | **FAIL** 50–76° | **FAIL** | **FAIL** | **FAIL** 52–77° | **FAIL** | **FAIL** |
| [6](#6-knees-and-thighs) Apron over a tall man's knee (≥ 25 mm) | **FAIL** −1 mm | **FAIL** | **FAIL** | **FAIL** −1 mm | **FAIL** | **FAIL** |
| [6](#6-knees-and-thighs) Rise housing over the knee | – | **FAIL** −5 mm | – | – | **FAIL** −5 mm | – |
| [6](#6-knees-and-thighs) Slide drawer out, over the thigh | – | – | **FAIL** −1 mm | – | – | **FAIL** −1 mm |
| [6](#6-knees-and-thighs) Slide slate tilting past the top's edge | – | – | **FAIL** 12 mm in | – | – | **FAIL** 12 mm in |
| [6](#6-knees-and-thighs) Turn cylinder vs knees and toes | – | – | – | **PASS** 213 mm | **PASS** | **PASS** |
| [6](#6-knees-and-thighs) Turn slab corner vs the opening's wall (≥ 3 mm) | – | – | – | **FAIL** 0.3 mm | **FAIL** | **FAIL** |
| [6](#6-knees-and-thighs) Turn cylinder vs the steel ring (≥ 10 mm) | – | – | – | **MARG** 5 mm | **MARG** | **MARG** |
| [7](#7-glare) Chandelier mirrors in the picture | **PASS** 122 mm clear | **PASS** | **PASS** | **PASS** 127 mm clear | **PASS** | **PASS** |
| [7](#7-glare) North door mirrors in the picture (≤ 5 %) | **MARG** 37 % | **MARG** | **MARG** | **MARG** 38 % | **MARG** | **MARG** |
| [8](#8-seating) Place width, knee room, chairs vs legs | **PASS** | **PASS** | **PASS** | **PASS** | **PASS** | **PASS** |
| [8](#8-seating) Walkway past the east and west ends | **MARG** 1073 | **MARG** | **MARG** | **MARG** 1073 | **MARG** | **MARG** |
| [8](#8-seating) Leaf caddy to the table's end | **FAIL** 830 mm | **FAIL** | **FAIL** | – | – | – |

## The people

| | Eye height (z) | Body | Source |
| --- | --- | --- | --- |
| Spec adult | 1190 (733 above the seat) | median woman: shoulder 564 above the seat, upper limb 720 | eye from the spec, close to a median woman's 748; body ANSUR II |
| Child | 1060 | the spec adult scaled by 0.82 | eye from the spec; scaling assumed |
| Tall adult | 1317 (860 above the seat) | 95th-percentile man: shoulder 653, upper limb 853, knee 602 | ANSUR II |

Body dimensions are ANSUR II (U.S. Army, 2012), as tabulated by the
[NC State Ergonomics Center](https://ergocenter.ncsu.edu/wp-content/uploads/sites/358/2026/02/01-Anthropometry-Summary-Tables.pdf)
from [Gordon et al. 2014](https://apps.dtic.mil/sti/pdfs/ADA611869.pdf). Everyone sits with the
eye 200 mm outside the edge (the spec), 400 mm with Slide out (the design's "sits back 200 mm").

## 1. Own view

![Section through a long-side seat with sightlines from three eyes over each seat screen to the center screen](figures/own-view-section.svg)

The open Fold lid's top stands 101 mm up and hides the nearest 10 mm of the lit area from the
spec adult with Turn, 42 mm with Leaf, where the well's lip adds its own 15 mm strip. Rise and
Slide hide nothing with Turn; with Leaf the lip alone costs 15 mm, 27 mm from Slide's sat-back eye.
A child's lower eye (z 1060) loses 50 to 150 mm behind Fold and Rise, up to a fifth of the
screen's depth.

![Plan of the lit area showing the strips hidden from the south-west and east seats](figures/own-view-plan.svg)

## 2. Privacy

![Plan of sightlines from every other seat to the south-west seat's screen, seated and standing](figures/privacy-plan.svg)

Nobody across, on the diagonal or at an end can see any seat's screen: they are behind it (Fold,
Rise) or the table's edge is in the way (Slide). Only the neighbour on the same long side sees the
face, at 49° to 60° off its normal when seated, well past the film's 30°. Standing behind their own
chair that neighbour sees it 37° to 43° off at its centre and 30° to 33° at its near end, where a
tall one reads 8 % of a Fold bar. Privacy films leak until about 45°, so a standing neighbour is
the weak spot for all three.

## 3. Reading your own screen

![Sections of the three seat screens with the eye, sightline and screen normal](figures/reading-own-screen.svg)

Fold faces its owner squarely (1°) at 530 mm. Rise leans back only 18° and is read 32° off its
normal (40° for a tall adult); Slide sits in the lap, 58° below the horizon, which takes 40° of
head tilt. With the eyes covering the first 15° to 20° of a downward gaze
([OSHA](https://www.osha.gov/etools/computer-workstations/components/monitors)), every variant asks
the head for more than the 25° that [ISO 11226](https://www.iso.org/standard/25573.html) accepts for
long holds ([bands](https://occup-med.biomedcentral.com/articles/10.1186/s12995-020-00286-9/tables/2)):
Fold just (27°), Rise 32°, Slide 40°. Glances are fine; reading a hand for minutes is not.

## 4. Reach

![Plan of the lit area shaded by how many seats can touch each point, upright, leaning and standing](figures/reach-plan.svg)

Sitting back in the chair, a median woman's fingertip reaches only the outer 45 mm of the
lit area. Leaning 30° forward she touches 26 % of it from a long seat and 23 % from an end; all six
together leave 9 % in the middle that nobody seated can touch. Standing and leaning over, each seat
reaches 35 % to 40 % and together they cover all of it. A child seated reaches 9 %; a tall man
leaning, 49 %.

## 5. Reading the center

![Plan heat maps of the smallest legible text height from the south-west and east seats](figures/center-legibility.svg)

From the seated eye the lit area is 52° (near edge) to 77° (far corner from an end seat) off its
normal, and 0.69 to 1.85 m away. At 20 arc-minutes, the preferred character size
([ANSI/HFES 100](https://www.taylorfrancis.com/books/e/9781315098128/chapters/10.1201/b22361-52);
16' is the floor, [FHWA](https://www.fhwa.dot.gov/publications/research/safety/98057/ch03.cfm)),
foreshortened by the angle, text must be 7 mm at the near edge, 16 to 21 mm in the middle, 23 mm at a
long seat's far edge and 45 mm (143 px) at an end seat's far edge.

## 6. Knees and thighs

![Section through a long-side seat with a tall man and a median woman under the apron, Rise housing, Slide drawer and Turn circle](figures/knees-section.svg)

The apron's underside is 629 mm off the floor; a 95th-percentile man's knee in a shoe reaches 627,
so it touches. The Rise housing (140 mm deep) sits right over that knee, 5 mm into it, and the
Slide drawer out sits over the thighs with the same 1 mm shortfall even with the chair pushed back
200 mm. The Turn slab's 357 mm circle clears every knee and toe by 213 mm, but its corners pass
the opening's side walls with 0.3 mm to spare, and the steel ring with 5 mm.

## 7. Glare

![Section and plan showing the chandelier's reflection on the wood and the north door's reflection on the screen](figures/glare.svg)

The chandelier's lowest point (z 1700) mirrors onto the wood, 122 mm clear of the lit area for the
worst eye (a tall adult at an end seat). It would enter the picture below z 1361 for that eye, and
any part of the fixture at 1700 more than 325 mm from the centre does too, so a fixture wider than
about 650 mm shows. The north door is the real glare: from both south seats the open doorway fills
37 % of the picture by day.

## 8. Seating

![Plan of the dining zone with six chairs, legs, 610 mm places and clearances to the walls](figures/seating-plan.svg)

Places are 920 mm apart on the long sides against the 610 mm
[NKBA](https://kb.nkba.org/uploads/2022/05/Kitchen-Planning-Guidelines.pdf) asks for, each place ends
200 mm short of a corner, and chairs clear the legs by 131 mm when tucked in. The north side has
1264 mm to the wall, room to walk behind a seated diner (44 in); the east and west ends have 1073 mm,
only enough to edge past one (36 in). The leaf caddy, as placed, stands 830 mm from the east end,
behind the east seat.

## What fails, and what would pass

| Check | Now | A value that passes | What it costs |
| --- | --- | --- | --- |
| Apron over a tall man's knee | bottom at 629 | apron 53 mm deep instead of 76 (bottom at 652), or chairs 23 mm lower | Less apron to hide the Slide drawer's 72 mm front; the steel ring carries the load either way |
| Rise housing over the knee | 140 deep at v 112 | 110 deep, or the slot moved inboard so the housing starts past v 134 | 110 cannot stow a 126 mm travel; inboard raises the screen into the center's sightline |
| Rise reading angle | recline 18° | recline 35° (adult 13°, child 1°, tall 21°) | The top drops 17 mm and moves 33 mm inboard; a tall standing neighbour's angle falls from 33° to 30° |
| Fold own view with Leaf | lid open 135° hides 42 mm | 155° hides 29 mm with Leaf, 0 with Turn | Owner reads it 21° off its normal instead of 1° |
| Leaf lip | 15 mm strip at every seat | keep game graphics 20 mm in from the long edges | None on the table; a margin in the screens |
| Slide drawer out over the thigh | front bottom at 631 | none within the apron; lift the slate out and hold it | The drawer is a dock, not a reading position |
| Slide slate tilt vs the top's edge | travel 224 | travel 231 | 7 mm more slide |
| Turn slab vs the opening | 708 wide, 0.3 mm | 702 wide (5 mm reveal) for 3 mm, 698 (7 mm) for 5 mm | A wider shadow line around the slab when it is a dining top |
| Turn vs steel ring | 5 mm | ring inner width 734 or more (+10) | The ring moves 5 mm outward on each side, still hidden under the stiles |
| Leaf caddy | at (1900, 600), 830 from the table | against the east wall with its south end north of the table's corner, y ≥ 700 | None |
| Design text | "two fifths", "40° to 70°", "250 mm", "15 to 50 mm" | about a quarter leaning; 52° to 77°; 600 mm for every seat; 10 to 42 mm | Wording only |

## Could not be determined

- Where the Slide slate lies in its drawer and what it tilts about; the clash above assumes it lies
  against the front and tilts on its near edge.
- The Rise housing's depth front to back (assumed 70 mm) and the screen's place on the panel.
- The chandelier's diameter, and how bright the door is against the OLED; the door figure is
  geometry only and ignores the north players' own heads, which block part of it.
- How fast a given privacy film goes dark between 30° and 45°: the standing results depend on it.
- Reach is a sphere of one arm's length about each shoulder, with assumed trunk angles; real reach
  over a raised Fold lid or Rise panel is less.
