# Will it wobble?

No. The table weighs about **220 to 240 kg**. A firm 100 N shove moves its top about
**0.06 mm**, twenty times less than a good ordinary dining table moves under the same push.
Its first sway frequency is **15 Hz**, above the range a person's footsteps can drive. A
100 kg person sitting on the edge sinks it 1.7 mm at most, half what the ordinary table gives.
It cannot rock on a real floor, and it cannot be tipped by anyone sitting on it.

Every top member is fixed to steel along the opening only, so the seasons move the table's
outer edges and never the opening. Nothing in the top jams, opens or splits from one year to
the next. The leg core, the aprons' tenons, the glass, the leaves and the Turn slab all pass.
What remains open is listed first, below.

Every number on this page comes from [`sims/structure_check.py`](../sims/structure_check.py),
which reads [`spec/table.json`](../spec/table.json). The models are hand formulas, each named
in the script, and good to within about a factor of two. The margins are larger than that.

![Sideways movement under a 100 N shove](figures/structure-sway.svg)

## What is still marginal or open

| | Item | What to do |
| --- | --- | --- |
| Marginal | **Battery bay.** The box between the two north seats, as [`hidden.py`](../model/gametable/geometry/hidden.py) places it, is 350 × 192 × 58 mm. That holds about **0.4 kWh** of LiFePO4 cells, not the 1 kWh and 11 kg its label says: about 1.4 hours of play. | Let the box hang to 120 mm deep. No knee reaches the space between the two north chairs. It then holds about 1.15 kWh (10 kg), or about 4 hours. See [hardware.md](hardware.md#power). |
| Marginal | **No inverter is placed.** The OLED takes mains AC, and the hidden parts have no inverter. | Add a 300 W pure-sine inverter (about 150 × 100 × 50 mm) beside the center computer in the south bay. |
| Marginal | **The Turn's display cable runs through the hollow 25 mm stub axle.** An HDMI 2.1 plug is about 21 × 11 mm, so the bore cannot pass a plug. | Pull the cable through before fitting its plug, or use a 30 mm axle with a 22 mm bore. |
| Marginal | **The Rise housing** reaches 627 mm above the floor, 14 mm below the aprons' 641 mm knee line. It sits 136 to 166 mm in from the edge, over the thighs. | Shorten the housing by 14 mm, or accept it for tall sitters. |
| Open | **Guard trough under the Turn slab.** The turning edge sweeps down to 367 mm above the floor, with nothing between it and a hand reaching up from under the table. | A steel trough curved at 380 mm radius under the swept volume |
| Open | **Prices** for display-grade anti-glare glass, the Visual Planet touch foil and a Kinetrol damper | Quotes; see [hardware.md](hardware.md) |

The geometry helper's other hidden parts match these studies:

- the ring, the braced corners with their gusset and flange, and the leg cores;
- the M10 levelers;
- the glass seat angle with a 3 mm air gap over the panel;
- the trunnions, the latch pins 250 mm from the axle, and the 16 N·m·s/rad damper.

The hidden model draws the core 421 mm long, starting 18 mm below the top under its flange.
The spec gives 439 mm. Both leave the same wood around it.

## Mass

![Mass by material for the six combinations](figures/structure-mass.svg)

| | Leaf | Turn |
| --- | --- | --- |
| Walnut: stiles, end rails, legs, aprons | 85 kg | 85 kg |
| Walnut: veneered leaves / slab face (6 mm walnut on honeycomb) | 13 kg | 7 kg |
| Steel: ring 40 × 64 × 4, braced corners, leg cores, flanges, levelers | 66 kg | 66 kg |
| Steel: glass seat angle and display tray / slab cassette | 14 kg | 8 kg |
| Glass, 1236 × 706 × 8 mm | 18 kg | 18 kg |
| 55-in OLED ([14.1 kg without stand](https://www.displayspecifications.com/en/model/1fde401f)) | 14 kg | 14 kg |
| Bronze, mechanisms, seat screens, computers | 15 kg | 19 kg |
| Battery, as the north bay holds it | 4 kg | 4 kg |
| **Total, Fold seats** | **230 kg** | **222 kg** |
| Rise / Slide seats | 236 / 240 kg | 228 / 232 kg |

- Walnut is 610 kg/m³ at 12 % moisture ([Wood Database](https://www.wood-database.com/black-walnut/)).
  Steel is 7850 kg/m³, glass 2500 kg/m³. The honeycomb core is assumed at 4 kg/m².
- Each foot carries **540 to 590 N**. On a 50 mm leveler pad that is 0.30 MPa, less than the
  0.54 MPa a chair glide puts on the floor under a 100 kg sitter.
- **Assumed:** 8 kg of flanges, bolts and levelers; 6 kg of computers and wiring; per-seat
  mechanism and screen weights from [hardware.md](hardware.md). A 120 mm battery box adds
  6 kg.
- A good solid walnut dining table weighs about 50 kg. This one weighs four and a half times
  as much.

## Stiffness

### Sideways shove

The load is **100 N** (assumed): a firm hand push, or a hip bump as someone stands up. Each
leg is a column standing on a leveler, which acts as a pin. At the top, the braced corner
holds it: two 40 × 64 tubes and an 8 mm gusset from the ring to the leg core, in series with
the ring. The wood leg and the steel core bend together. The aprons' wedged tenons stiffen
the frame further but are not counted. Per leg: `k = 1 / (∫x²/EI dx + h²/k_joint)`, with
h = 673 mm.

| | Joint stiffness | Movement at 100 N | First sway frequency |
| --- | --- | --- | --- |
| **This table** | 234 to 307 kN·m/rad | **0.057 mm** | **15.0 Hz** |
| Ordinary good walnut table, glued mortise-and-tenon aprons | 10 kN·m/rad (assumed) | 1.2 mm | 7.1 Hz |

![First sway frequency](figures/structure-frequency.svg)

- **What a person notices.** No published threshold for "table wobble" turned up, so this
  page uses two yardsticks. The first is a good ordinary table, the kind Derek's current one
  is, modelled the same way. The second is frequency: below about 9 Hz a structure can be
  driven by the harmonics of footsteps, and above it, it only rings briefly after a bump
  ([Allen and Murray, AISC](https://ej.aisc.org/index.php/engj/article/download/1151/1150)).
  This table clears both by a wide margin.
- **The joint is steel.** Each core bolts to its corner through a flange with four M10 class
  8.8 bolts, torqued to preload. A 300 N shove puts 50 N·m on each leg, which pulls about
  300 N on a bolt against roughly 25 kN of preload. The flange never opens, and the legs come
  off to move the table. The leg column hardly matters. With no core at all, the sway would be
  0.060 mm. The core's job is to carry the flange.
- **Sliding before tipping.** A sideways push slides the table at about 650 to 680 N
  (friction 0.3, assumed). Tipping it would take 1,780 to 1,850 N. Lifting the far feet by
  pressing down on a long edge would take 2,200 kg. Sitting on any edge or corner is safe.
- **What the model leaves out:** slip at the leveler pads and the give of a floating plank
  floor. Both could double these numbers. That would still be ten times stiffer than the
  ordinary table.

### The leg: core and apron tenons

![One corner from above](figures/structure-corner.svg)

| | |
| --- | --- |
| Apron tenons | 12 × 26 mm, stacked, with a 6 mm shoulder above and below, 20 to 32 mm in from the outer faces |
| Core | 60 × 60 × 5, 40 mm in from both outer faces, in a 62 mm bore. **8 mm of wood** between the bore and the tenons' mortises. |
| Where the core stops | 266 mm above the floor (439 mm long). Where the taper narrows the leg there, 8 mm of wood remains on the core's inner side. |
| Seasons | The leg moves 1.8 mm across its 130 mm. The core floats on elastomer shims, and the tenon ends stand 1 mm proud, so the leg moves ±0.9 mm around them. |

### Pushing down on the edge

Each edge is a beam between legs, `δ = PL³/48EI`, taken simply supported, so these are upper
bounds.

| Load | Long edge | Long edge, Slide | Opening edge (ring + stile) | End edge | Ordinary table |
| --- | --- | --- | --- | --- | --- |
| 400 N: pushing up to stand (assumed 40 % of 100 kg) | 0.69 mm | 0.79 mm | 0.17 mm | 0.05 mm | 1.30 mm |
| 981 N: a 100 kg person sits on it | 1.69 mm | 1.93 mm | 0.41 mm | 0.12 mm | 3.19 mm |

A long side's first vertical bounce is about **18 Hz**. On the Slide table, each drawer cuts
its apron down to the 4 mm above the drawer front, so the stile carries that edge alone. It
still gives less than the ordinary table.

### Leaves (Leaf)

The leaves are 6 mm of walnut on each face of a cross-banded core, 760 mm long, bevelled to
sit on the well's 45° slopes. Bearing at mid-bevel, a leaf spans 740 mm. The core's own
stiffness is not counted. Under load, each bevel also pushes outward on the frame with a
force equal to its share of the load, which the steel-held opening takes.

| Load at its middle | Sag | Room below it | Face stress |
| --- | --- | --- | --- |
| 300 N, leaning | 0.7 mm | 3 mm (well 25, leaf 22) | 1.8 MPa |
| 981 N, someone sits on it | 2.2 mm | 3 mm | 6.0 MPa, against a breaking strength of 101 MPa |

### Center glass

The glass is 8 mm, 1236 × 706 mm, on a steel angle inside the ring, with a 3 mm air gap above
the panel. Model: Roark, a simply supported plate with the load on a 50 mm patch.

| Load | Sag | Stress |
| --- | --- | --- |
| 200 N, two forearms | 0.5 mm | 7 MPa |
| 981 N, someone sits on it | 2.4 mm, inside the 3 mm gap | 32 MPa |

The glass sits 3 mm clear of the wood on every side, and because the opening is held by the
steel, that gap never closes. Seen at 60°, a pixel appears 5.7 mm from where a finger lands
on the glass, plus 1.7 mm for every millimetre of air gap.

### The Turn slab

| | |
| --- | --- |
| Mass | 46.2 kg: walnut veneer 3.2, honeycomb 3.5, glass 17.5, OLED 14.1, cassette 8 (assumed) |
| Balance | Center of gravity 11 mm off the axle, toward the screen: 5.0 N·m at 90°, or 14 N at the edge. It comes to rest screen-down, ready for dinner. |
| Rotational inertia | 1.95 kg·m² |
| Gaps | The long edges (radius 355.2 mm) and the stiles' faces (358.2 mm) are arcs about the axle, **3.0 mm apart at every angle**. That is too narrow for a fingertip, and the slab cannot bind. The end gaps are 2 mm. |
| Someone sits on the latched slab's edge | 346 N·m about the axle. Two latch pins per end, 250 mm from the axle, take 693 N each, well within a 6 mm steel pin (about 5 kN in shear). Each trunnion carries 717 N. |
| Damping | 16 N·m·s/rad holds a 30 N shove plus the imbalance under 1 rad/s: a half turn takes 3 s or more, with under 1 J of energy. Undamped, the same shove would spin it to 3.5 rad/s. |

For a child's hand, the moving gap is a constant 3 mm, below what a fingertip can enter.
Furniture finger-entrapment guidance treats gaps by size bands ([CEN/TR 17202](https://standards.iteh.ai/catalog/standards/cen/802c9c29-5a82-4ee0-b06b-d9c0fcf7d001/cen-tr-17202-2018)).
The latch pins seat only at 0° and 180°. The one remaining exposure is from below, which the
guard trough (still open) would close.

**What the open ring gives up.** With no cross members, the frame's resistance to twisting
comes only from its tubes twisting (41 N/mm at a foot). A bolt-in cross member under the
Leaf's panel would add 12 %; the Turn cannot take one. Neither matters for wobble, because
sway runs through the corners.

## Wood movement

![Seasonal movement against the room the spec gives it](figures/structure-movement.svg)

The design case is a 5 % moisture swing: about 5 % in a heated winter house (Purdue gives
4.5 % at 20 % RH, [FNR-163](https://www.extension.purdue.edu/extmedia/FNR/FNR-163.pdf)) to
about 10 % in a humid summer. Solid walnut moves 0.00274 per 1 % flat-sawn and 0.00190
quarter-sawn ([Wood Handbook coefficients, reproduced here](https://www.thesolidwoodflooringcompany.com/wp-content/uploads/2023/02/WoodMovement.pdf)).
Veneered panels are assumed to move 0.0002 per 1 %.

| Part | Moves (flat-sawn) | Room the spec gives it |
| --- | --- | --- |
| Stile, 330 mm (boards 190 + 140) | 4.5 mm | Fixed at the opening edge, with slotted screws outboard. The outer edge is free, and each Fold lid or Rise slot sits whole in the 190 mm outer board. |
| End rail, 344 mm across its grain (boards 190 + 151) | ±2.4 mm about its mean | A 3 mm setback from the stiles' ends. **Fit it at 7 to 8 % moisture:** built bone-dry in winter, it would grow 4.7 mm and stand proud of the stiles in summer. |
| Three veneered leaves | 1.3 mm | 4 mm |
| Veneered Turn face | 0.7 mm | 3 mm |
| Glass in the opening | none (the opening is held by steel) | 3 mm |
| Leg, 130 mm across | 1.8 mm | The core floats, and the tenon ends stand 1 mm proud |
| Apron, 64 mm tall | 0.9 mm | Its tenons sit in mortises along the leg's grain, which does not move |
| Fold lid, 124 mm deep | 1.7 mm | A 1 mm gap all round, with lid and pocket cut from the same board |

## Rocking on an uneven floor

- **Floor:** a floating plank floor is usually laid flat to about 3/16 in over 10 ft
  (assumed). Across this table's feet, that is up to **3.5 mm** out of plane.
- **Table:** the open frame twists easily (41 N/mm at a foot), and each foot carries about
  560 N. The table's own weight therefore keeps all four feet down on a floor up to 13 mm
  out of plane. **It cannot rock.** Instead, the top twists by however much the floor is out.
- **So set the levelers once** to make the top flat, not just to stop a rock. Use the M10
  leveler in each sabot, adjusted through a slot at the sabot's back, with a hard nylon or
  felt pad. Avoid soft rubber, which would add sideways give at the floor. Re-check after the
  first winter. With the top flat to about 1 mm, the glass sits on its angle without twist
  and the Turn latches line up.

## Below the top

The aprons and the ring's underside both sit 641 mm above the floor. The Slide drawer box
ends 5 mm short of the ring. The Rise housing reaches 627 mm (see the list at the top). The
center computer and network switch sit in the south bay. The battery and charger sit in the
north bay, between the two north seats.
