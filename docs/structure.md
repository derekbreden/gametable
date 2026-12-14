# Will it wobble?

No, once four things the spec leaves open are drawn the right way. The table weighs about
**230 kg**. A firm 100 N shove moves its top about **0.1 mm**, ten times less than a good
ordinary dining table moves under the same push. Its first sway frequency is **10 to 15 Hz**,
above the range a person's footsteps can drive. Two parts of the design as drawn do not work,
and four more are marginal. Each is listed below with its fix.

Every number on this page comes from [`sims/structure_check.py`](../sims/structure_check.py),
which reads [`spec/table.json`](../spec/table.json). The models are hand formulas, each one
named in the script. Their answers are good to within about a factor of two. The margins
below are larger than that.

![Sideways movement under a 100 N shove](figures/structure-sway.svg)

## What fails, what is marginal, and the fix

| | Problem | Fix (spec not changed; for the lead) |
| --- | --- | --- |
| **Fails** | **Turn slab jams.** The slab's rounded corner sweeps 355.7 mm from the axle, and the stile's face is 356.0 mm away: 0.3 mm of clearance. The spec's own `swept_radius` (357) is larger than the opening's half-width (356). | Cut the stiles' inner faces and the slab's long edges as arcs centred on the axle, 3 mm apart. The gap then stays 3 mm through the whole turn: too narrow for a finger, and the slab can never bind. |
| **Fails** | **Wood movement.** The three leaves move 17 mm across their width from winter to summer, and the drawing gives them 4 mm. A solid 708 mm Turn face moves 10 mm inside a 2 + 2 mm reveal. | Leaves and the Turn face become 5 to 6 mm sawn walnut on a stable core (cross-banded ply for the leaves, an aluminium honeycomb panel for the slab). They look and wear like solid walnut and move less than 1 mm. |
| Marginal | The wedged through-tenon fixes the stile to the leg 251 mm from the opening, and the steel ring holds the stile at the opening. The 3.4 mm of seasonal movement between those two points will split the stile. | Fix every top member to the ring along the opening edge only, and use slotted screws everywhere else. Cut the tenon's mortise 4 mm long across the table and drive the wedges lengthwise. It still shows as wedged end grain. |
| Marginal | The 344 mm end rails move 4.7 mm across their grain against the stiles' stable ends. Their end faces will step in and out of line with the stiles. | Fix each end rail at the opening edge, glue only that end of its joint to the stile, and set its end face 3 mm back from the stiles as a deliberate shadow line. |
| Marginal | 6 mm cover glass sags 1.2 mm under two leaning forearms (200 N), and 5.8 mm if someone sits on it, onto the OLED below. The ring's inside (1254 × 724) is larger than the glass (1242 × 712), so nothing steel holds the glass up. The glass is also the same size as the wood opening, with no gap for the wood to move. | Use 8 mm glass (0.5 mm sag under 200 N; 2.4 mm and 33 MPa if sat on). Seat it on a steel angle welded inside the ring, with a 3 mm air gap above the panel and 3 mm clearance to the wood all round, which the bronze trim covers. |
| Marginal | The leg joint relies on one 300 mm tube from the ring corner to the leg, and half of each leg's moment twists that tube. The spec does not size the leg core. | Brace each corner: a second tube to the ring's end member and an 8 mm gusset between the two, plus a 60 × 60 × 5 leg core bolted through a flange. This makes the joint 2.5 times stiffer, and the legs come off to move the table. |

Smaller points: the Slide drawer box (240 mm) runs back exactly to the ring's outer face
(y = 402 mm), so make it 230 mm and leave room for the runner's rear bracket. The Rise lift
reaches 622 mm above the floor, 7 mm below the aprons' 629 mm knee line. The ring's underside
sits at 625 mm, at the same height as the aprons.

## Mass

![Mass by material for the six combinations](figures/structure-mass.svg)

| | Leaf | Turn |
| --- | --- | --- |
| Walnut: stiles, end rails, legs, aprons | 87 kg | 87 kg |
| Walnut: leaves / slab face | 12 kg | 11 kg |
| Steel: ring, braced corners, leg cores, plates | 64 kg | 64 kg |
| Steel: glass seat and display tray / slab cassette | 14 kg | 8 kg |
| Glass (6 mm as drawn) | 13 kg | 13 kg |
| 55-in OLED ([14.1 kg without stand](https://www.displayspecifications.com/en/model/1fde401f)) | 14 kg | 14 kg |
| Bronze, mechanisms, seat screens, computers | 16 kg | 19 kg |
| Battery, 1 kWh | 11 kg | 11 kg |
| **Total, Fold seats** | **232 kg** | **228 kg** |
| Rise / Slide seats | 238 / 241 kg | 234 / 237 kg |

- Walnut is 610 kg/m³ at 12 % moisture ([Wood Database](https://www.wood-database.com/black-walnut/)).
  Steel is 7850 kg/m³, glass 2500 kg/m³.
- Each foot carries **560 to 590 N** (57 to 60 kg). On a 50 mm leveler pad that is 0.30 MPa,
  about half what a chair glide puts on the floor under a 100 kg sitter (0.54 MPa). The plank
  floor sees less from the table than from its own chairs.
- **Assumed:** the leg core and bracket sizes recommended above; 8 kg of plates, bolts and
  levelers; 6 kg of computers and wiring; per-seat mechanism and screen weights from
  [hardware.md](hardware.md).
- A good solid walnut dining table weighs about 50 kg. This one is 4.5 times heavier, and
  nearly half of that is wood.

## Stiffness

### Sideways shove

The load is **100 N** (assumed) at the top's edge: a firm hand push, or a hip bump as someone
stands up. The steel does all the work. The legs are columns standing on levelers, which
act as pins, and each one is held at the top by its steel joint. The wooden joints are made to
slide with the seasons, so they are not counted. Per leg:
`k = 1 / (h³/3EI_core + h²/k_joint)` with h = 655 mm.

| | Joint stiffness, kN·m/rad | Movement at 100 N | First sway frequency |
| --- | --- | --- | --- |
| As drawn: one diagonal tube, 50 × 50 × 4 core (assumed) | 138 to 145 | **0.12 mm** | **10.3 Hz** |
| Braced corner, 60 × 60 × 5 core | 321 to 423 | 0.05 mm | 15.5 Hz |
| ... plus a 30 × 60 steel tube inside each uncut apron (Fold, Rise) | 481 to 657 | 0.04 mm | 17.4 Hz |
| Ordinary good walnut table, glued mortise-and-tenon aprons | 10 (assumed) | 1.2 mm | 7.1 Hz |

- **What a person notices.** No published threshold for "table wobble" turned up, so this
  page uses two yardsticks. The first is a good ordinary table, the kind Derek's current one
  is, modelled the same way. The second is frequency: structures below about 9 Hz can be
  driven by the harmonics of footsteps, and above it they only ring briefly after a bump
  ([Allen and Murray, AISC](https://ej.aisc.org/index.php/engj/article/download/1151/1150)).
  The table as drawn clears both, and braced it clears both by a wide margin.
- **The joint is where tables wobble, and here it is all steel.** Each leg core bolts to its
  corner bracket through a 12 mm flange with four M10 class 8.8 bolts, torqued to preload.
  A 300 N shove puts 49 N·m on each leg, which pulls about 300 N on a bolt against roughly
  25 kN of preload. The flange never opens, so it behaves like a weld.
- **The leg's wood is a sleeve.** The core sits in its bore with 1 mm of clearance and
  elastomer shims, not glue. A 130 mm leg shrinks 1.8 mm across its grain each winter, and
  glued onto steel it would crack.
- **Sliding before tipping.** A sideways push slides the table at about 680 N (friction 0.3,
  assumed) and would only tip it at 1850 N. Pressing down on the middle of a long edge cannot
  lift the far feet short of 2,200 kg. Sitting on an edge or a corner is safe at any body
  weight.
- **What the model leaves out:** slip at the leveler pads and the give of a floating plank
  floor. Both add movement at the floor, which could double these numbers. That would still
  be five times stiffer than the ordinary table.

![First sway frequency](figures/structure-frequency.svg)

### Pushing down on the edge

Each edge is a beam between two legs: the long side spans 1772 mm, the end 712 mm between the
stiles. The formula is `δ = PL³/48EI`, taken simply supported, so these numbers are upper
bounds.

| Load | Long edge | Long edge, Slide (apron cut) | Opening edge (ring + stile) | End edge | Ordinary table, long edge |
| --- | --- | --- | --- | --- | --- |
| 400 N: pushing up to stand (assumed 40 % of 100 kg) | 0.64 mm | 0.79 mm | 0.13 mm | 0.05 mm | 1.30 mm |
| 981 N: a 100 kg person sits on it | 1.57 mm | 1.93 mm | 0.32 mm | 0.12 mm | 3.19 mm |

The 57 mm top is half as springy as a good ordinary table's edge. A long side's first vertical
bounce is about **18 Hz**. The Slide drawers cut each apron down to 4 mm above the drawer
front, so on that variant the stile carries the edge alone. It still gives less than the
ordinary table.

### Leaves (Leaf)

A 412 × 710 × 22 mm leaf, spanning 710 mm along its grain:

| Load at its middle | Sag | Room below it | Bending stress |
| --- | --- | --- | --- |
| 300 N, leaning | 0.5 mm | 3 mm (the bronze ledge) | 1.6 MPa |
| 981 N, someone sits on it | 1.7 mm | 3 mm | 5.2 MPa, against a breaking strength of 101 MPa |

A leaf never touches the glass, even with an adult sitting on it. A veneered leaf on a
cross-banded core (the fix for its movement) is at least as stiff.

### The Turn slab

| | |
| --- | --- |
| Mass | 45.9 kg: walnut face 10.7, glass 13.1, OLED 14.1, cassette 8 (assumed) |
| Balance | The centre of gravity is 6.4 mm off the axle, toward the screen: 2.9 N·m at 90°, which is 8 N at the edge. Two short lead bars on the walnut side zero it. |
| Rotational inertia | 1.95 kg·m² |
| Someone sits on the latched slab's edge | 347 N·m about the axle. With two latch pins per end, 250 mm either side of the axle, each pin takes 695 N, well within a 6 mm steel pin (about 5 kN in shear). Each trunnion carries 716 N. |
| Undamped | A 30 N shove at the edge spins it to 3.3 rad/s within 45°, with the edge moving at 1.2 m/s. That is how a finger gets hurt. |
| Damped | A rotary damper of about **13 N·m·s/rad** holds that same shove under 1 rad/s, a half turn in 3 s or more, with 1 J of energy at most. |

Making it safe for a child's hand:

- Cut the stile faces and slab edges as concentric arcs, which also fixes the jam. The moving
  gap is then a constant 3 mm, under the 4 to 5 mm a fingertip can enter. Furniture
  finger-entrapment guidance treats gaps by size bands ([CEN/TR 17202](https://standards.iteh.ai/catalog/standards/cen/802c9c29-5a82-4ee0-b06b-d9c0fcf7d001/cen-tr-17202-2018)).
- Under the slab, a steel trough curved at 380 mm radius closes the swept volume from below.
  No hand reaching up from under the table can meet the turning edge, and the trough carries
  the battery and computers.
- Latches are spring index plungers that seat only at 0° and 180°, released by the two bronze
  levers together. The slab cannot be let go of halfway through a turn.
- The damper resists in both directions: a bidirectional unit, or two one-way units back to
  back.

**What the open ring gives up.** With no cross members, the ring's long sides span 1294 mm,
and the frame's resistance to twisting comes only from its four tubes twisting (44 N/mm at a
foot). The Leaf center can take a bolt-in cross member under the panel, but it adds only 12 %.
The Turn center cannot take one at all. Neither matters for wobble, because sway runs through
the corners, not the middle.

## Wood movement

![Seasonal movement against the clearance drawn](figures/structure-movement.svg)

The design case is a 5 % moisture swing: about 5 % in a heated winter house (Purdue gives
4.5 % at 20 % RH, [FNR-163](https://www.extension.purdue.edu/extmedia/FNR/FNR-163.pdf)) to
about 10 % in a humid summer. Movement per 1 % of moisture is 0.00274 flat-sawn and 0.00190
quarter-sawn ([Wood Handbook coefficients, reproduced here](https://www.thesolidwoodflooringcompany.com/wp-content/uploads/2023/02/WoodMovement.pdf)).

| Part | Flat-sawn | Quarter-sawn | What the joinery must allow |
| --- | --- | --- | --- |
| Stile, 330 mm across | 4.5 mm | 3.1 mm | Fixed at the opening edge, so the outer edge moves. Every screw outboard of that line sits in a slot. |
| Stile, opening to leg tenon (251 mm) | 3.4 mm | 2.4 mm | The tenon's mortise is 4 mm long across the table. |
| End rail, 344 mm across its grain | 4.7 mm | 3.3 mm | Fixed at the opening, 3 mm shadow line at the end face |
| One leaf, 412 mm | 5.6 mm | 3.9 mm | Solid leaves fail (17 mm for three, 4 mm of room): use a veneered core |
| Turn face, 708 mm | 9.7 mm | 6.7 mm | Solid fails: use a veneered core |
| Fold lid, 124 mm deep | 1.7 mm | 1.2 mm | A 1 mm gap all round, lid and pocket cut from the same board |
| Leg, 130 mm | 1.8 mm | 1.2 mm | The core floats in its bore |

Because every member is fixed to steel along the opening edge, the **opening never changes
size**. That is what lets the glass, the leaves' ledge and the Turn slab's 3 mm gap stay true
in every season. Quarter-sawn stock for the stiles and end rails cuts all of these movements
by a third.

## Rocking on an uneven floor

- **Floor:** a floating plank floor is usually laid flat to about 3/16 in over 10 ft
  (assumed). Across this table's 1804 × 1246 mm foot rectangle, that is up to **3.5 mm**
  out of plane.
- **Table:** the open frame twists easily (44 N/mm at a foot), and each foot carries about
  570 N. The table's own weight therefore keeps all four feet down on a floor up to 13 mm
  out of plane. **It cannot rock.** Instead, the top twists by however much the floor is out.
- **So set the levelers once** to make the top flat, not just to stop a rock. An M10 or M12
  leveler sits in each sabot, adjustable through a 6 mm slot at the sabot's back, with a
  hard nylon or felt pad. Avoid soft rubber pads: they would add sideways give at the floor.
  Re-check after the first winter. With the top flat to about 1 mm, the glass sits on its
  setting blocks without twist, and the Turn latches line up.
