# Will it wobble?

No. The table weighs about **230 to 250 kg**. A firm 100 N shove moves its top about
**0.06 mm**, twenty times less than a good ordinary dining table moves under the same push.
Its first sway frequency is **15 Hz**, above the range a person's footsteps can drive. A
100 kg person sitting on the edge sinks it 1.7 mm at most, half what the ordinary table gives.

Every top member is fixed to steel along the opening only, so the seasons move the table's
outer edges and never the opening. Nothing in the top jams, opens or splits from one year to
the next.

One joint in the current spec does not fit as written, and a few items are marginal or still
open. They are listed first, below.

Every number on this page comes from [`sims/structure_check.py`](../sims/structure_check.py),
which reads [`spec/table.json`](../spec/table.json). The models are hand formulas, each named
in the script, and good to within about a factor of two. The margins are larger than that.

![Sideways movement under a 100 N shove](figures/structure-sway.svg)

## What still fails, what is marginal, what is open

| | Item | What to do |
| --- | --- | --- |
| **Fails as written** | **The leg core cannot sit in the middle of the leg.** The aprons' through-tenons run 20 to 32 mm in from the leg's outer faces. A centred 60 mm core in its 62 mm bore starts at 34 mm, leaving 2 mm of wood between mortise and bore. | Set the core 40 mm in from both outer faces, which leaves 8 mm of wood. Because the leg's inner faces taper, the core must then stop **266 mm above the floor** (439 mm long), where the leg narrows to 110 mm. This costs no stiffness. Sway is 0.057 mm with that core, 0.058 mm with a full-length 50 × 50 × 4 core, and 0.060 mm with no core at all. The corner joint sets the sway, not the column. The core's job is to carry the bolted flange. |
| Marginal | The two stacked apron tenons, each 32 mm tall, fill the apron's whole 64 mm. The upper one's mortise is therefore open at the top of the leg, and nothing holds its 20 mm outer wall from splitting out. | Make each tenon 26 mm tall, with a 6 mm shoulder above the upper one and below the lower one. Leave the tenon ends 1 mm proud and chamfered: the leg grows and shrinks ±0.9 mm around them across the year. |
| Marginal | The Turn slab's balance puts its centre of gravity 11 mm off the axle, toward the screen, because the glass is heavy and the veneered face light. That is 5 N·m. Ballasting it level would take 17 kg. | Leave it unbalanced. Screen-down (dinner) is then the slab's resting position, and the damper turns the 5 N·m into a slow return to it. Size the damper at **16 N·m·s/rad**, not the 13 noted in the spec. That keeps a 30 N shove plus the imbalance under 1 rad/s. |
| Marginal | The Rise lift reaches 635 mm above the floor, 6 mm below the aprons' 641 mm knee line. | Trim 6 mm from the mechanism's depth, or accept it. It sits 80 to 145 mm in from the edge, where thighs are. |
| Open | **The guard trough under the Turn slab** is not adopted. Without it, the turning edge sweeps down to 367 mm above the floor with nothing between it and a hand reaching up from under the table. | A steel trough curved at 380 mm radius under the swept volume. It also carries the battery and computers. |
| Open | The prices of display-grade anti-glare glass, the Visual Planet touch foil and a Kinetrol damper | Quotes. See [hardware.md](hardware.md). |

## Mass

![Mass by material for the six combinations](figures/structure-mass.svg)

| | Leaf | Turn |
| --- | --- | --- |
| Walnut: stiles, end rails, legs, aprons | 85 kg | 85 kg |
| Walnut: veneered leaves / slab face (6 mm walnut on honeycomb) | 12 kg | 7 kg |
| Steel: ring 40 × 64 × 4, braced corners, leg cores, flanges, levelers | 66 kg | 66 kg |
| Steel: glass seat angle and display tray / slab cassette | 14 kg | 8 kg |
| Glass, 1236 × 706 × 8 mm | 18 kg | 18 kg |
| 55-in OLED ([14.1 kg without stand](https://www.displayspecifications.com/en/model/1fde401f)) | 14 kg | 14 kg |
| Bronze, mechanisms, seat screens, computers | 16 kg | 19 kg |
| Battery, 1 kWh | 11 kg | 11 kg |
| **Total, Fold seats** | **237 kg** | **229 kg** |
| Rise / Slide seats | 243 / 247 kg | 235 / 239 kg |

- Walnut is 610 kg/m³ at 12 % moisture ([Wood Database](https://www.wood-database.com/black-walnut/)).
  Steel is 7850 kg/m³, glass 2500 kg/m³. The honeycomb core is assumed at 4 kg/m².
- Each foot carries **560 to 610 N**. On a 50 mm leveler pad that is 0.31 MPa, less than the
  0.54 MPa a chair glide puts on the floor under a 100 kg sitter.
- **Assumed:** 8 kg of flanges, bolts and levelers; 6 kg of computers and wiring; per-seat
  mechanism and screen weights from [hardware.md](hardware.md).
- A good solid walnut dining table weighs about 50 kg. This one weighs nearly five times as
  much.

## Stiffness

### Sideways shove

The load is **100 N** (assumed): a firm hand push, or a hip bump as someone stands up. Each
leg is a column standing on a leveler, which acts as a pin. At the top, the braced corner
holds it: two 40 × 64 tubes and a gusset, in series with the ring. The wood leg and the steel
core bend together. The aprons' wedged tenons stiffen the frame further, but are not counted.
Per leg: `k = 1 / (∫x²/EI dx + h²/k_joint)`, with h = 673 mm.

| | Joint stiffness | Movement at 100 N | First sway frequency |
| --- | --- | --- | --- |
| **This table** | 234 to 307 kN·m/rad | **0.057 mm** | **14.8 Hz** |
| Ordinary good walnut table, glued mortise-and-tenon aprons | 10 kN·m/rad (assumed) | 1.2 mm | 7.1 Hz |

![First sway frequency](figures/structure-frequency.svg)

- **What a person notices.** No published threshold for "table wobble" turned up, so this
  page uses two yardsticks. The first is a good ordinary table, the kind Derek's current one
  is, modelled the same way. The second is frequency: below about 9 Hz, a structure can be
  driven by the harmonics of footsteps; above it, it only rings briefly after a bump
  ([Allen and Murray, AISC](https://ej.aisc.org/index.php/engj/article/download/1151/1150)).
  This table clears both by a wide margin.
- **The joint is where tables wobble, and here it is steel.** Each core bolts to its corner
  through a flange with four M10 class 8.8 bolts, torqued to preload. A 300 N shove puts
  50 N·m on each leg, which pulls about 300 N on a bolt against roughly 25 kN of preload. The
  flange never opens, and the legs come off to move the table.
- **The core floats in its bore**, 1 mm clear, on elastomer shims. A 130 mm leg shrinks 1.8 mm
  across its grain each winter, and glued onto steel it would crack.
- **Sliding before tipping.** A sideways push slides the table at about 680 N (friction 0.3,
  assumed) long before it could tip it, at 1,840 N. Lifting the far feet by pressing down on
  a long edge would take 2,260 kg. Sitting on any edge or corner is safe.
- **What the model leaves out:** slip at the leveler pads and the give of a floating plank
  floor. Both could double these numbers. That would still be ten times stiffer than the
  ordinary table.

### Pushing down on the edge

Each edge is a beam between legs, `δ = PL³/48EI`, taken simply supported, so these are upper
bounds.

| Load | Long edge | Long edge, Slide | Opening edge (ring + stile) | End edge | Ordinary table |
| --- | --- | --- | --- | --- | --- |
| 400 N: pushing up to stand (assumed 40 % of 100 kg) | 0.69 mm | 0.79 mm | 0.17 mm | 0.05 mm | 1.30 mm |
| 981 N: a 100 kg person sits on it | 1.69 mm | 1.93 mm | 0.41 mm | 0.12 mm | 3.19 mm |

A long side's first vertical bounce is about **17 Hz**. On the Slide table, each drawer cuts
its apron down to the 4 mm above the drawer front, so the stile carries that edge alone. It
still gives less than the ordinary table.

### Leaves (Leaf)

Each 412 × 710 × 22 mm leaf is 6 mm of walnut on each face of a cross-banded core. It spans
710 mm along its grain. The core's own stiffness is not counted.

| Load at its middle | Sag | Room below it | Face stress |
| --- | --- | --- | --- |
| 300 N, leaning | 0.6 mm | 3 mm (the bronze ledge) | 1.8 MPa |
| 981 N, someone sits on it | 1.9 mm | 3 mm | 5.8 MPa, against a breaking strength of 101 MPa |

### Center glass

The glass is 8 mm, 1236 × 706 mm, on a steel angle inside the ring, with a 3 mm air gap above
the panel. Model: Roark, a simply supported plate with the load on a 50 mm patch.

| Load | Sag | Stress |
| --- | --- | --- |
| 200 N, two forearms | 0.5 mm | 7 MPa |
| 981 N, someone sits on it | 2.4 mm, inside the 3 mm gap | 32 MPa |

The glass is 3 mm clear of the wood on every side. The opening is held by the steel, so that
gap never closes. Seen at 60°, a pixel appears 5.7 mm from where a finger lands on the glass,
plus 1.7 mm for every millimetre of air gap.

### The Turn slab

| | |
| --- | --- |
| Mass | 46.2 kg: walnut veneer 3.2, honeycomb 3.5, glass 17.5, OLED 14.1, cassette 8 (assumed) |
| Balance | Centre of gravity 11 mm off the axle, toward the screen: 5.0 N·m at 90°, or 14 N at the edge. The slab rests screen-down. |
| Rotational inertia | 1.95 kg·m² |
| Gaps | The long edges (radius 355.2 mm) and the stiles' faces (358.2 mm) are arcs about the axle: **3.0 mm apart at every angle**. That is too narrow for a fingertip, and the slab cannot bind. The end gaps are 2 mm. |
| Someone sits on the latched slab's edge | 346 N·m about the axle. Two latch pins per end, 250 mm from the axle, take 693 N each, well within a 6 mm steel pin (about 5 kN in shear). Each trunnion carries 717 N. |
| Undamped | A 30 N shove at the edge, plus the imbalance, spins it to 3.5 rad/s within 45°. |
| Damped | 16 N·m·s/rad holds that under 1 rad/s: a half turn takes 3 s or more, with under 1 J of energy. |

For a child's hand: the moving gap is a constant 3 mm, below what a fingertip can enter, and
furniture finger-entrapment guidance treats gaps by size bands ([CEN/TR 17202](https://standards.iteh.ai/catalog/standards/cen/802c9c29-5a82-4ee0-b06b-d9c0fcf7d001/cen-tr-17202-2018)).
The latch pins seat only at 0° and 180°. The one remaining exposure is from below, which the
guard trough (still open) closes.

**What the open ring gives up.** With no cross members, the frame's resistance to twisting
comes only from its tubes twisting (41 N/mm at a foot). A bolt-in cross member under the
Leaf's panel would add 12 %. The Turn cannot take one. Neither matters for wobble, because
sway runs through the corners.

## Wood movement

![Seasonal movement against the room the spec gives it](figures/structure-movement.svg)

The design case is a 5 % moisture swing: about 5 % in a heated winter house (Purdue gives
4.5 % at 20 % RH, [FNR-163](https://www.extension.purdue.edu/extmedia/FNR/FNR-163.pdf)) to
about 10 % in a humid summer. Solid walnut moves 0.00274 per 1 % of moisture flat-sawn and
0.00190 quarter-sawn ([Wood Handbook coefficients, reproduced here](https://www.thesolidwoodflooringcompany.com/wp-content/uploads/2023/02/WoodMovement.pdf)).
Veneered panels are assumed to move 0.0002 per 1 %.

| Part | Moves (flat-sawn) | Room the spec gives it |
| --- | --- | --- |
| Stile, 330 mm across | 4.5 mm | Fixed at the opening edge, slotted screws outboard; the outer edge is free |
| End rail, 344 mm across its grain | ±2.4 mm about its mean | A 3 mm setback from the stiles' ends. **Fit it at 7 to 8 % moisture**: built bone-dry in winter, it would grow 4.7 mm and stand proud of the stiles in summer. |
| Three veneered leaves | 1.2 mm | 4 mm |
| Veneered Turn face | 0.7 mm | 3 mm |
| Glass in the opening | none (the opening is held by steel) | 3 mm |
| Leg, 130 mm across | 1.8 mm | The core floats; the apron tenon ends sit 1 mm proud |
| Apron, 64 mm tall | 0.9 mm | Its tenons sit in mortises along the leg's grain, which does not move |
| Fold lid, 124 mm deep | 1.7 mm | A 1 mm gap all round, with lid and pocket cut from the same board |

## Rocking on an uneven floor

- **Floor:** a floating plank floor is usually laid flat to about 3/16 in over 10 ft
  (assumed). Across this table's feet, that is up to **3.5 mm** out of plane.
- **Table:** the open frame twists easily (41 N/mm at a foot), and each foot carries about
  580 N. The table's own weight therefore keeps all four feet down on a floor up to 14 mm out
  of plane. **It cannot rock.** Instead, the top twists by however much the floor is out.
- **So set the levelers once** to make the top flat, not just to stop a rock. An M10 or M12
  leveler sits in each sabot, adjusted through a slot at the sabot's back, with a hard nylon
  or felt pad. Avoid soft rubber, which would add sideways give at the floor. Re-check after
  the first winter. With the top flat to about 1 mm, the glass sits on its angle without
  twist and the Turn latches line up.

## Below the top

The aprons and the ring's underside both sit 641 mm above the floor. The Rise lift reaches
635 mm, 6 mm lower (see the table at the top). The Slide drawer box ends 5 mm short of the
ring.
