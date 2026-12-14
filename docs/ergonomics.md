# Ergonomics

The table checked with ray and plane geometry against published body sizes. Every number below
comes from [`spec/table.json`](../spec/table.json) and the scripts in [`sims/`](../sims/), which
also draw every figure on this page. Where the spec leaves a part's placement open, the scripts
follow the scene's construction in `model/gametable/geometry/seats.py`.

```sh
python3 sims/run_all.py      # about 10 s, standard library only; exits 1 while any check fails
```

## Summary

**PASS** meets the stated threshold. **MARG** (marginal) is within a few millimetres or degrees of
it. **FAIL** misses it. **ACCEPTED** misses it by design, for the reason given under
[What is accepted](#what-is-accepted). A dash means the check does not apply.

| Check | Leaf + Fold | Leaf + Rise | Leaf + Slide | Turn + Fold | Turn + Rise | Turn + Slide |
| --- | --- | --- | --- | --- | --- | --- |
| [1](#1-own-view) Center screen hidden from your own eye, spec adult (≤ 10 mm) | **FAIL** 40 mm | **FAIL** 30 mm | **PASS** 0 | **PASS** 8 mm | **PASS** 0 | **PASS** 0 |
| [1](#1-own-view) Same, child | **ACCEPTED** 115 mm | **ACCEPTED** 132 mm | **ACCEPTED** 18 mm | **ACCEPTED** 63 mm | **ACCEPTED** 79 mm | **PASS** 0 |
| [2](#2-privacy) Anyone else seated reads your screen | **PASS** nobody, 50° | **PASS** 53° | **PASS** 49° | **PASS** 50° | **PASS** 53° | **PASS** 49° |
| [2](#2-privacy) A neighbour standing behind their chair | **ACCEPTED** 30° | **ACCEPTED** 30° | **ACCEPTED** 33° | **ACCEPTED** 30° | **ACCEPTED** 30° | **ACCEPTED** 33° |
| [3](#3-reading-your-own-screen) Own screen, angle off its normal (≤ 20°) | **MARG** 16° (child 28°) | **MARG** 14° (tall 22°) | **MARG** 16° (child 24°) | **MARG** | **MARG** | **MARG** |
| [3](#3-reading-your-own-screen) Own screen's lit area in its owner's view | **PASS** 100 % | **PASS** 100 % | **MARG** 97 % | **PASS** | **PASS** | **MARG** |
| [3](#3-reading-your-own-screen) Own screen, head tilt (ISO 11226, ≤ 25°) | **ACCEPTED** 26° | **ACCEPTED** 29° | **ACCEPTED** 41° | **ACCEPTED** | **ACCEPTED** | **ACCEPTED** |
| [3](#3-reading-your-own-screen) Own screen, distance (≥ 500 mm) | **MARG** 558 (child 477) | **MARG** 534 (child 450) | **MARG** 575 (child 469) | **MARG** | **MARG** | **MARG** |
| [4](#4-reach) Leaning, a seat touches about a quarter | **PASS** 25 % | **PASS** | **PASS** | **PASS** 26 % | **PASS** | **PASS** |
| [5](#5-reading-the-center) Center seen 52° to 77° off straight-on | **PASS** 50–76° | **PASS** | **PASS** | **PASS** 52–77° | **PASS** | **PASS** |
| [6](#6-knees-and-thighs) Apron over a tall man's knee (≥ 25 mm) | **MARG** +11 mm | **MARG** | **MARG** | **MARG** +11 mm | **MARG** | **MARG** |
| [6](#6-knees-and-thighs) Rise well over the knee | – | **MARG** 0 mm | – | – | **MARG** 0 mm | – |
| [6](#6-knees-and-thighs) Slide drawer stowed, over the knee | – | – | **MARG** +13 mm | – | – | **MARG** +13 mm |
| [6](#6-knees-and-thighs) Slide drawer out, over the thigh | – | – | **ACCEPTED** +10 mm | – | – | **ACCEPTED** +10 mm |
| [6](#6-knees-and-thighs) Slide slate clears the edge before it tilts | – | – | **PASS** 8 mm | – | – | **PASS** 8 mm |
| [6](#6-knees-and-thighs) Turn slab's sweep vs knees and toes | – | – | – | **PASS** 215 mm | **PASS** | **PASS** |
| [6](#6-knees-and-thighs) Turn slab's edge vs the opening, whole turn (≥ 3 mm) | – | – | – | **PASS** 3.0 mm | **PASS** | **PASS** |
| [6](#6-knees-and-thighs) Turn slab's sweep vs the steel ring (≥ 10 mm) | – | – | – | **PASS** 11.8 mm | **PASS** | **PASS** |
| [7](#7-glare) Chandelier, 640 wide at z 1700, mirrors outside the picture | **PASS** 5 mm spare | **PASS** | **PASS** | **PASS** 22 mm spare | **PASS** | **PASS** |
| [7](#7-glare) A lamp 600 above the glass stays out for every seat | **MARG** needs 626 | **MARG** | **MARG** | **PASS** needs 599 | **PASS** | **PASS** |
| [7](#7-glare) North door's daylight in the picture | **ACCEPTED** 37 % | **ACCEPTED** | **ACCEPTED** | **ACCEPTED** 38 % | **ACCEPTED** | **ACCEPTED** |
| [8](#8-seating) Place width, knee room, chairs vs legs | **PASS** | **PASS** | **PASS** | **PASS** | **PASS** | **PASS** |
| [8](#8-seating) Walkways past the ends | **ACCEPTED** 1073 | **ACCEPTED** | **ACCEPTED** | **ACCEPTED** 1073 | **ACCEPTED** | **ACCEPTED** |
| [8](#8-seating) Leaf caddy clear of the east seat | **PASS** 512 mm | **PASS** | **PASS** | – | – | – |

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

With Turn the spec adult sees the whole center past every seat screen except the nearest 8 mm
behind an open Fold lid (30° above the table, its top 74 mm up); the Rise bar's cap just grazes
the sightline to the near edge. With Leaf the well's sides slope at 45° to the glass, so the well
itself hides nothing from an adult, but the glass lies 25 mm lower and a Fold lid's or Rise bar's
shadow on it reaches 40 or 30 mm in.

![Plan of the lit area showing the strips hidden from the south-west and east seats](figures/own-view-plan.svg)

## 2. Privacy

![Plan of sightlines from every other seat to the south-west seat's screen, seated and standing](figures/privacy-plan.svg)

Nobody across, on the diagonal or at an end sees any seat's screen: they are behind it (Fold,
Rise) or the table's edge is in the way (Slide). The neighbour on the same long side sees the face
49° to 62° off its normal when seated, well past the film's 30°. Standing behind their own chair
that neighbour sees it 38° to 43° off at its centre and 30° to 33° at its near end.

## 3. Reading your own screen

![Sections of the three seat screens with the eye, sightline and screen normal](figures/reading-own-screen.svg)

All three face the spec adult within 14° to 16°, 534 to 575 mm away. Rise lifts its whole lit bar
clear of the slot. The Slide drawer's front hides the slate's nearest 3 % from the sat-back eye.
The head tilts 26° (Fold), 29° (Rise) and 41° (Slide) once the eyes have taken the first 15° to 20°
of the gaze ([OSHA](https://www.osha.gov/etools/computer-workstations/components/monitors)), against
the 25° that [ISO 11226](https://www.iso.org/standard/25573.html) accepts for long holds
([bands](https://occup-med.biomedcentral.com/articles/10.1186/s12995-020-00286-9/tables/2)).

## 4. Reach

![Plan of the lit area shaded by how many seats can touch each point, upright, leaning and standing](figures/reach-plan.svg)

Sitting back in the chair, a median woman's fingertip reaches only the outer 45 mm of the lit
area. Leaning 30° forward she touches 26 % of it from a long seat and 23 % from an end, and all six
together leave 9 % in the middle that nobody seated can touch. Standing and leaning over, each seat
reaches 35 % to 40 % and together they cover all of it.

## 5. Reading the center

![Plan heat maps of the smallest legible text height from the south-west and east seats](figures/center-legibility.svg)

From the seated eye the lit area is 52° (near edge) to 77° (far corner from an end seat) off its
normal, and 0.69 to 1.85 m away. At 20 arc-minutes, the preferred character size
([ANSI/HFES 100](https://www.taylorfrancis.com/books/e/9781315098128/chapters/10.1201/b22361-52);
16' is the floor, [FHWA](https://www.fhwa.dot.gov/publications/research/safety/98057/ch03.cfm)),
foreshortened by the angle, text must be 7 mm at the near edge, 16 to 21 mm in the middle, 23 mm at a
long seat's far edge and 45 mm (143 px) at an end seat's far edge.

## 6. Knees and thighs

![Section through a long-side seat with a tall man and a median woman under the apron, Rise lift, Slide drawer and Turn circle](figures/knees-section.svg)

The apron's underside at 641 clears a 95th-percentile man's knee by 11 mm and a median man's by
63 mm. The Rise lift lives in a closed well 135 mm deep, 124 to 178 mm in from the edge, with its
guides and drive at the slot's ends; the tip of a 95th-percentile man's knee reaches the well's
front corner with nothing to spare, and median knees stop 50 mm short of it. The Turn slab's long
edges and the stiles' faces are arcs about the axle 3.0 mm apart, so the slab turns in its opening
with that gap all the way round; its 355 mm sweep clears every knee and toe by 215 mm and the steel
ring by 11.8 mm.

## 7. Glare

![Section and plan showing the chandelier's reflection on the wood and the north door's reflection on the screen](figures/glare.svg)

The chandelier's lowest point (z 1700) mirrors onto the wood, 122 mm clear of the lit area for the
worst eye, a tall adult at an end seat. Parts of the fixture at that height stay out of the picture
within 325 mm of the centre with Leaf and 342 mm with Turn, so the 640 mm limit holds with 5 and
22 mm to spare. A lamp lower than 599 mm above the Turn glass, or 601 mm above the Leaf's top
surface, would show for that same eye.

## 8. Seating

![Plan of the dining zone with six chairs, legs, 610 mm places and clearances to the walls](figures/seating-plan.svg)

Places are 920 mm apart on the long sides against the 610 mm
[NKBA](https://kb.nkba.org/uploads/2022/05/Kitchen-Planning-Guidelines.pdf) asks for, each place ends
200 mm short of a corner, and chairs clear the legs by 131 mm tucked in. The north side has 1264 mm
to the wall, room to walk behind a seated diner (44 in). The leaf caddy stands north of the east
seat, 512 mm clear of its chair and 832 mm from the table's corner.

## What is accepted

| Result | Why it stands |
| --- | --- |
| A child loses 18 to 132 mm of the center near their own edge | A child sits on a booster. |
| The head bows 26° to 41° to read a seat screen | Any screen at table height is read with the head bowed; fine for glances at a hand, not for long reading. |
| The Slide drawer out sits 10 mm over a tall man's thigh | The drawer is a dock: the slate lifts out and is held. |
| The north door's daylight fills 37 % of the picture for the south seats | The room's light, handled with a sheer curtain. |
| 1073 mm past each end, 832 mm from the corner to the leaf caddy | Room to edge past a seated diner, not to walk behind one. |
| A neighbour standing behind their chair sees the near end of your screen at 30° | Standing up to look is a choice; seated, nobody can. |

## What still fails

| Check | Result | A value that passes | What it costs |
| --- | --- | --- | --- |
| Leaf + Fold, own view | 40 mm hidden | Fold open 170° (4 mm) | The owner reads the bar 36° off its normal instead of 16° |
| Leaf + Rise, own view | 30 mm hidden | no recline does it (25 mm at 40° to 44°); a lower bar leaves part of it in the slot | Keep game graphics 30 mm in from the long edges with Leaf + Rise, or pair Rise with Turn (0 mm) |

Marginal, with the value that clears it:

| Check | Result | Value | Cost |
| --- | --- | --- | --- |
| Apron over a tall man's knee | +11 mm | underside 656: apron 49 deep, or chairs 15 mm lower | Less apron for the Slide drawer's 60 mm front |
| Rise well over a tall man's knee | 0 mm at the knee's tip | slot centre 152 (one more millimetre inboard); 25 mm needs the well's front past the knee | None; the outer board is 190 wide |
| Slide drawer stowed over the knee | +13 mm | the same apron change | As above |
| A lamp 600 above the Leaf glass | needs 626 | lowest point 601 above the top surface | None at z 1700 |

## Could not be determined

- How fast a given privacy film goes dark between 30° and 45°: the standing results depend on it.
- Where the knee's tip sits against the Rise well within a few millimetres: it depends on how far
  in the chair is drawn, modelled at the spec's 330 mm.
- How bright the door is against the OLED. The door result is geometry only and ignores the north
  players' own heads, which block part of it.
- Reach is a sphere of one arm's length about each shoulder with assumed trunk angles; real reach
  over a raised Fold lid or Rise bar is less.
- The bodies under the table are straight-line outlines on ANSUR II dimensions, with a 25 mm heel.
