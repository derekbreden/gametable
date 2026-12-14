# Will it wobble?

No. The steel inside the table holds each leg so firmly that a firm shove moves the top
about a twentieth of what it moves a good ordinary dining table. The table weighs about
240 to 250 kg, so it cannot rock on a real floor and no one sitting on it can tip it.

![How far the top moves when shoved](figures/structure-sway.svg)

How sure is that? Every number here comes from hand calculation: textbook beam and column
formulas, each named in the script. Hand formulas like these are good to about a factor of
two. Each comparison below is wider than that.

## The answers, with their caveats

| Question | Answer | How sure |
| --- | --- | --- |
| How heavy? | **238 to 253 kg**, depending on the version. A good solid walnut dining table weighs about 50 kg. | Good to about 5 %. Wood density varies from board to board. |
| How far does the top move under a firm 100 N shove? | **About 0.06 mm.** A good ordinary table moves 1.2 mm in the same model. | A factor of two either way. Slip at the feet and the give of a floating plank floor are not counted, and they could double it. At twice the figure, it is still ten times stiffer than the ordinary table. |
| Does it shake when bumped? | Its first sway frequency is **about 14 Hz** (14.0 Hz for the heaviest version), against 7 Hz for the ordinary table. Footsteps can only drive a structure that sways below about 9 Hz ([Allen and Murray, AISC](https://ej.aisc.org/index.php/engj/article/download/1151/1150)). | Frequency goes as the square root of stiffness, so a factor of two in stiffness moves it to about 9.9 Hz. That is still above 9. |
| How far does the edge sink when someone sits on it? | **Up to 1.7 mm** for a 100 kg person on the middle of a long side (1.9 mm on the Slide version), against 3.2 mm for the ordinary table | Simply supported beams, so this is the most it can be. The real figure is less. |
| Can it rock? | **No.** Its own weight keeps all four feet down on a floor up to 14 mm out of level. A typical plank floor is out by up to 3.5 mm across these feet. | Floor flatness is assumed from a common floating-floor tolerance of 3/16 in over 10 ft. |
| Can it tip? | **No.** A sideways push slides it at about 700 to 720 N, long before the 1,900 to 1,960 N that would tip it. Sitting on an edge or a corner would need a person of about 2,400 kg to lift the far feet. | That figure only means "impossible". The margin is a hundredfold, far wider than any error in the model. |

## How each leg is held

![How each leg is held](figures/structure-corner.svg)

Real tables wobble at the joint between leg and top. Here that joint is steel.

- **The brace.** Two steel tubes and an 8 mm gusset tie a welded steel ring under the top to a
  60 × 60 × 5 mm steel core in each leg.
- **The bolts.** The core bolts to the brace through a flange with four preloaded M10 bolts. A
  300 N shove pulls about 300 N on a bolt, against roughly 25 kN of preload, so the flange
  never opens. The legs come off to move the table.
- **The core.** It sits 40 mm in from the leg's two outer faces and runs 439 mm down from the
  top, stopping 266 mm above the floor where the taper leaves no room. The aprons' wedged
  tenons (12 × 26 mm, with 6 mm shoulders, standing 1 mm proud) pass beside it, with 8 mm of
  wood between.
- **The joint stiffness.** The braced corner is 234 to 307 kN·m/rad. A glued mortise-and-tenon
  apron joint is taken as 10 kN·m/rad (assumed).
- **The leg column hardly matters.** Without any core, the sway would be 0.060 mm instead of
  0.057 mm. The core's job is to carry the bolted flange.

## How heavy, part by part

![How heavy it is](figures/structure-mass.svg)

| | Leaf | Turn |
| --- | --- | --- |
| Walnut: stiles, end rails, legs, aprons | 85 kg | 85 kg |
| Walnut: veneered leaves, or the slab's face on honeycomb and the coopered guard under its swing | 13 kg | 18 kg |
| Steel: ring, braces, leg cores, flanges, levelers | 66 kg | 66 kg |
| Steel: display tray, or the slab's cassette | 14 kg | 8 kg |
| Glass, 1236 × 706 × 8 mm | 18 kg | 18 kg |
| 55-in OLED ([14.1 kg without stand](https://www.displayspecifications.com/en/model/1fde401f)) | 14 kg | 14 kg |
| Bronze, mechanisms, seat screens, computers, inverter | 18 kg | 24 kg |
| Battery, 1.15 kWh | 10 kg | 10 kg |
| **Total, Fold seats** | **238 kg** | **244 kg** |
| Rise / Slide seats | 244 / 247 kg | 250 / 253 kg |

- Walnut is 610 kg/m³ at 12 % moisture ([Wood Database](https://www.wood-database.com/black-walnut/)).
- **Assumed:**
  - the honeycomb at 4 kg/m²;
  - 8 kg of flanges, bolts and levelers, and 6 kg of computers and wiring;
  - small seat parts (the sprung leather pads in the Fold pockets, the walnut backs on the
    Rise screens).

  The leaf case stands apart from the table and is not counted.
- Each foot carries **580 to 620 N**. On a 50 mm leveler pad that is 0.32 MPa at most, less than the
  0.54 MPa a chair glide puts on the floor under a 100 kg sitter.

## The top, the leaves and the glass

| Load | What it does | Room it has |
| --- | --- | --- |
| A 100 kg person sitting on a leaf's middle | The leaf sags 2.2 mm. It spans 740 mm, bearing on its 45° bevels. | 3 mm above the glass |
| The same person sitting on the bare glass | The 8 mm glass sags 2.4 mm and is stressed to 32 MPa | 3 mm above the panel |
| Two forearms leaning on the glass (200 N) | 0.5 mm, 7 MPa | |
| Pushing up from the edge to stand (400 N) | The long edge sinks 0.7 mm. The ordinary table sinks 1.3 mm. | |

- **What the numbers rest on.** The leaves' figure counts only their two 6 mm walnut faces, so
  the real sag is less. The glass figure uses Roark's plate formula. Tempered glass breaks at
  well over 100 MPa.
- **Parallax.** Seen at 60°, a pixel appears 5.7 mm from where a finger lands on the glass,
  plus 1.7 mm for every millimeter of air gap.

## The Turn slab

- **Weight and balance.** It weighs 46 kg. Its center of gravity sits 11 mm off the axle,
  toward the screen, so unlatched it comes to rest screen-down, ready for dinner.
- **The gap.** Its long edges and the stiles' faces are arcs about the axle, **3 mm apart at
  every angle**. That is too narrow for a fingertip, and the slab cannot bind.
- **Speed.** A damper of 16 N·m·s/rad keeps a 30 N shove under 1 rad/s, so a half turn takes
  3 s or more. Undamped, the same shove would spin it to 3.5 rad/s.
- **Someone sitting on the latched slab's edge.** That puts 346 N·m about the axle. The four
  6 mm latch pins, 250 mm from the axle, take 693 N each, against about 5 kN that a pin can
  carry in shear. Each trunnion carries 717 N.
- **The cable.** The display cable's plug passes through the west trunnion's hollow 30 mm axle,
  which has a 22 mm bore. An HDMI plug is about 21 × 11 mm.
- **The guard.** A coopered half barrel of seventeen walnut staves, 12 mm thick, held by three
  bronze bands, with a thin walnut head at each end, hangs from the ring under the swing on
  bronze lugs. It sits 3.8 mm outside the turning edge and 351 mm above the floor at its
  lowest. No hand can reach the edge from below. It weighs about 14 kg: 12 kg of walnut and
  3 kg of bronze. Finger-entrapment guidance for furniture is
  [CEN/TR 17202](https://standards.iteh.ai/catalog/standards/cen/802c9c29-5a82-4ee0-b06b-d9c0fcf7d001/cen-tr-17202-2018).

## Room for the seasons

![Room for the seasons](figures/structure-movement.svg)

Walnut moves across its grain as the air dries in winter and dampens in summer: about a 5 %
change in moisture, from about 5 % in a heated winter house ([Purdue FNR-163](https://www.extension.purdue.edu/extmedia/FNR/FNR-163.pdf))
to about 10 % in summer. Flat-sawn walnut moves 0.27 % for each 1 % of moisture
([Wood Handbook coefficients](https://www.thesolidwoodflooringcompany.com/wp-content/uploads/2023/02/WoodMovement.pdf)).

- **The opening.** Every top member is screwed tight to the steel along the opening's edge
  only, and through slots everywhere else. So the opening never changes size; the table's outer
  edges move instead. The 330 mm stiles move 4.5 mm at their outer edges.
- **Leaves and slab face.** These are 6 mm walnut on a stable core, which moves about a tenth as
  much as solid wood (assumed). The three leaves move 1.3 mm in 4 mm of room, and the Turn face
  0.7 mm in its 3 mm gap.
- **End rails.** They move ±2.4 mm behind a 3 mm setback from the stiles' ends. Fit them at 7 to
  8 % moisture. Built bone-dry in winter, they would grow 4.7 mm and stand proud in summer.
- **Legs.** The leg moves 1.8 mm across its 130 mm. The core floats in its bore on soft shims,
  and the tenon ends stand 1 mm proud so the leg can move around them.

## Rocking and leveling

The steel frame twists easily (41 N/mm at a foot), and each foot carries about 600 N, so the
table settles onto all four feet on any ordinary floor. It cannot rock. On a floor that is
out of level, the top twists by the same amount instead.

So the levelers are set once to make the top flat, using the M10 leveler in each bronze sabot,
with a hard nylon or felt pad. Avoid soft rubber, which would add sideways give. Re-check
after the first winter.

## Below the top

- **Knee line.** The aprons and the steel ring's underside are 641 mm above the floor.
- **Rise housing.** It sits 137 to 167 mm in from the table's edge and reaches 627 mm above
  the floor. How that meets a seated person's knees is answered in [ergonomics.md](ergonomics.md).
- **Slide drawers.** The drawer box ends 5 mm short of the ring.
- **Under the top.** The battery sits between the two north seats; the center computer and
  inverter sit between the two south seats.

## Still open

- **Prices** for the display-grade anti-glare glass, the Visual Planet touch foil and a
  Kinetrol damper. These are sold by quote; see [hardware.md](hardware.md).

The checks behind every number are in [`sims/`](../sims/): run
`python3 sims/structure_check.py --figs`.
