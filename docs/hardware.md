# What it is made of

Every screen, mechanism and wire in the table is a part that can be bought today, except a few
simple custom pieces and three items that are sold only by quote. One small computer drives the
center screen and one more sits at each seat. A battery under the top runs a game night of
about four hours with no cord across the floor.

![How the screens are run](figures/hardware-electronics.svg)

Prices were seen on **2026-12-14** and are retail estimates, not quotes. "Quote" means the
maker publishes no price.

## Three findings that change the design

1. **"Etched" glass would blur the picture.** Architectural acid-etched low-iron glass
   ([Bendheim SatinTech](https://bendheim.com/?p=4621), Matelux, Optiwhite satin) is frosted.
   Six millimeters above the pixels, it turns 4K into a haze. The table needs display-grade
   anti-glare (AG) glass: a light etch on the top face only, with low haze. That glass is
   sold through display-glass fabricators by quote.
2. **The OLED must be LG's kind (WOLED), not QD-OLED.** QD-OLED panels such as
   [Samsung's S90F](https://www.samsung.com/us/tvs/oled-tv/55-class-oled-tvs90f-sku-qn55s90fafxza)
   have no polarizer, so in a lit room their "off" black looks gray-violet. That fails "black
   when off". LG's WOLED keeps a polarizer.
3. **One graphics card cannot drive seven screens.** Professional cards top out at four
   displays ([RTX A1000](https://www.cdw.com/product/nvidia-rtx-a1000-graphics-card-rtx-a1000-8-gb/8184482)).
   So the table uses one computer for the center and one Raspberry Pi 5 per seat, joined by
   Ethernet. That also means every seat is the same small, replaceable module.

## Center screen

| | Recommended | Alternative |
| --- | --- | --- |
| Panel | [LG OLED55C6PUA](https://www.lg.com/us/tvs/lg-oled55c6pua-oled-4k-tv) (2026 C6), 55-in 4K WOLED. $1,700 to $1,800 ([Best Buy](https://www.bestbuy.com/product/lg-55-class-c6-series-oled-evo-ai-4k-smart-webos-tv-2026/JJ8VPZKKP3)) | LG OLED55C5PUA (2025), same panel class, rated 133 W. About $1,040 ([Best Buy](https://www.bestbuy.com/site/-/6621828.p)) |
| Touch | [Visual Planet TouchFoil](https://www.exportworldwide.com/en/company/visualplanet/55-inch-touch-screen-overlay-is-ideal-for-large-pcap-displays) 55-in, projected-capacitive foil laminated under the glass. Works through 2 to 10 mm, 32 to 40 touches, USB HID. Quote. | [Zytronic ZYFILM](https://www.atar-el.com/product/zyfilm/) (up to 12 mm, quote), or a generic 55-in PCAP foil, 10 to 20 touches, $144 to $151 ([CJTouch](https://cjtouch.en.made-in-china.com/product/wZTtUprYXOVc/China-Nano-Touch-Foil-55-Inch-Interactive-Capacitive-Touch-Foil-Film.html)) |
| Cover glass | Display-grade AG low-iron tempered glass, 1236 × 706 × 8 mm, 3 mm clear of the wood, on a steel angle inside the ring. Quote; estimate $400 to $900. | Plain low-iron tempered glass with a separate AG film. Architectural etched glass is unsuitable. |
| Not chosen | An infrared touch frame ($175, [Walmart](https://www.walmart.com/c/kp/ir-touch-screen)) needs a raised bezel and reads cups, sleeves and crumbs as touches. LG's [55EF5G](https://solutions.lg.com/us/digital-signage/lg-55ef5g-p) signage OLED is rated for face-up use but is only full HD and largely discontinued. | |

The touch layer is laminated to the table's glass, so the panel underneath is just a picture.
When the TV fails or something better comes along, a new 55-inch panel goes in from below and
the touch, the glass and the trim stay. PCAP needs its firmware set to reject water, for spills.

**Lying flat.** No LG document for the C-series allows face-up mounting, so plan on the 1-year
warranty not covering it. The TV's vents are designed for upright use. Lying flat, its heat
rises into the glass, so the bay needs a fan-driven plenum: a quiet 120 mm fan drawing air
through the display tray, with an air gap of 3 mm or more under the glass. **Burn-in** is the
real risk with static boards. Countermeasures: LG's pixel shift and pixel refresher, boards
drawn on dark backgrounds, board elements that drift a few pixels over a session, a lowered
OLED light setting, and the screen covered and off between games.

**Parallax.** Seen at 60°, a pixel under 8 mm of glass appears about 5.7 mm away from where a
finger lands. Every millimeter of air gap adds 1.7 mm more. That is fine for cards and tokens
20 to 40 mm across. Keep the gap at 3 mm.

**Is there a better panel?** Not for this table. IPS signage panels glow gray and lose
contrast at 40 to 70° off-axis, and VA panels wash out. A full HD signage OLED would need 4K
to give sharp text across 1.2 m. WOLED is the right choice. The risk to manage is burn-in, not
the panel type.

## Seat screens

| | Recommended | Alternative |
| --- | --- | --- |
| 14-in bar (Fold, Rise) | [DFRobot DFR1125](https://www.dfrobot.com/product-2873.html): 14-in IPS, 3840 × 1100, 10-point capacitive touch, mini-HDMI + USB-C. $249. | [Wisecoco 14.5-in 2560 × 720 touch bar](https://www.newegg.com/p/3C6-02VD-008T4), $237 to $247 |
| 13.3-in slate (Slide) | [Waveshare 13.3-in HDMI LCD (H)](https://www.waveshare.com/13.3inch-hdmi-lcd-h.htm): 1920 × 1080 IPS, 10-point touch. $173. | A 12.7-in Android tablet such as the [Lenovo Idea Tab Pro](https://www.phonearena.com/news/lenovo-us-tablet-market-hero-samsung-apple-need-to-step-it-up-opinion_id169196) ($390 at launch), which has the battery needed to "lift out and hold like a hand of cards" without a cable |
| Privacy film | [3M ALCF-P ABR2](https://www.3m.com/3M/en_US/industrial-manufacturing-us/display-enhancement-and-protection-films-industrial-manufacturing/light-control-films/), 60° total view, which goes dark past about 30° each side. Sold as a [10-sheet kit, 14.8 × 11.9 in](https://www.jamindustrialsupply.com/product/advanced-light-control-film-alcf-abr2/), for $1,007: one sheet covers one seat. | The kit's standard film has an 11° bias. Order it with 0° bias, or rotate the sheet so the bias tips toward the player. |

The film goes on top of each display's touch glass. Capacitive touch works through a film this
thin, as phone privacy protectors show. The spec's 2560 × 1440 slate was not found as a touch
panel at 13.3 in. 1920 × 1080 is what exists.

## Mechanisms

| | Recommended | Alternative |
| --- | --- | --- |
| Fold: pocket | A 2 mm leather pad with a tooled line, on two light springs in each pocket, lifts the screen to meet the lid | |
| Fold: lid hinge and stay | Two [Southco E6 constant-torque hinges](https://southco.com/en_us_int/E6-ST) (about 0.9 N·m each, $69.20 at [DigiKey](https://www.digikey.com/en/products/detail/austin-hardware-and-supply/S%2520E6-10-212-50/15929275)) behind the bronze barrel, and a hard stop at 135° | [Sugatsune HG-TA20](https://www.sugatsune.com/content/site-assets/501_PDF/HG-TA_HG-TB.pdf) free-stop hinge (2 N·m, price not listed), which needs its own 135° stop |
| Rise: lift | [Actuonix L16-140-150-12-S](https://www.robotshop.com/products/actuonix-l16-linear-actuator-140mm-1501-12v-w-limit-switches): 140 mm stroke, 8 mm/s, limit switches. $88. A cam track at the top of its 123 mm of travel tips the screen back 32°. The guides and drive sit at the slot's ends, beside the screen. | A NEMA 11 stepper on a lead screw with two miniature rails, run by a TMC2209 driver in StealthChop, which is near silent. Parts about $40 (estimate). |
| Slide: drawer | A 9-in (229 mm) over-travel runner, so the slate clears the table's edge before it tilts: the 230 mm box must travel 232 mm. Over-travel side-mount runners are made in this length class, but none was priced. | [Blum Tandem 563H 9-in](https://zoro.com/blum-blum-9-tandem-plus-563h-full-extension-concealed-undermount-soft-close-slide-one-pair-563h2290b10/i/G906619525), soft close, $55 a pair. It is full extension only, about 229 mm, so the slate would stop just short of clearing the edge. [Accuride 3832EC 10-in](https://zoro.com/accuride-drawer-slide-sidebracket-mount-full-soft-close-pk2-12w-c-3832-e10d/i/G0605613) ($26) needs 254 mm and hits the ring. |
| Slide: tilting cradle | A pair of small friction hinges at the cradle's back edge and a pin in a cam slot in the drawer side that lifts it 16° as the drawer opens (custom, printed in PET-CF) | A small gas strut. Not researched. |
| Turn: trunnions | Two igus igubal flange bearings, self-aligning and grease-free, on hollow 30 mm stub axles with a 22 mm bore, so the display cable's plug passes through. The 25 mm size, [EFOM-25](https://www.tme.eu/en/details/efom-25/plain-bearings/igus/), is $21.51; the 30 mm size was not priced. | Steel pillow blocks (heavier, need grease) |
| Turn: damper | ACE FDT-70 rotary damper ([FDT-57 at RS](https://uk.rs-online.com/web/p/rotary-dampers/7933061), £38). It needs about 16 N·m·s/rad; most FDT units work in one direction, so fit two back to back. | Kinetrol vane damper (quote) |
| Turn: guard | A coopered half barrel under the slab's swing, so no hand can reach the turning edge from below: seventeen walnut staves 12 mm thick and about 60 mm wide, three bronze bands, a thin walnut head at each end, hung from the ring on bronze lugs. About 14 kg. Made by the joiner. The bands are commissioned (estimate $150 to $300). | |
| Turn: latches | Four [GN 617 index plungers](https://www.zoro.com/jw-winco-gn617-6-m12x15-ak-indexing-plunger-617-6-m12x15-ak/i/G4691805/), M12, 6 mm pin, $14, two per end, 250 mm off the axle, worked by the bronze levers | Kipp K1698, $110 to $137 each |

The loads and the safety reasoning behind these choices (pin forces, damping, the arc-shaped
gap) are in [structure.md](structure.md).

## Computing, wiring and sound

| | Recommended | Alternative |
| --- | --- | --- |
| Center computer | [Minisforum AI X1 Pro](https://store.minisforum.com/pages/home) mini PC, $743 to $995. It drives the OLED over HDMI 2.1, reads the touch foil over USB and runs the game for everyone. | Any small 4K-capable mini PC, about $350 (estimate). The games are boards and cards, not 3D. |
| Seat computer | [Raspberry Pi 5, 4 GB](https://www.raspberrypi.com/news/1gb-raspberry-pi-5-now-available-at-45-and-memory-driven-price-rises/), one per seat: $70 list, $110 at [SparkFun](https://www.sparkfun.com/raspberry-pi-5-4gb.html). It drives the seat screen, reads its touch, and runs the Rise lift. | One PC with a 4-output card plus USB touch hubs. That covers only four screens, so it does not work. |
| Network | An 8-port gigabit switch under the center; one Ethernet cable to each seat | Wi-Fi. Workable, but a wire never drops a card mid-trick. |
| Hinge and lift cables | Fold: an ultra-thin HDMI cable and a USB cable loop around the hinge axis in a slot at the lid's inboard edge. Rise: flat cables in a service loop on the lift carriage. Slide: a small cable chain on the drawer side. | Put the Pi inside the lid or carriage so only power and Ethernet cross the hinge |
| Sound | [Dayton DAEX25VT-4](https://parts-express.com/Dayton-Audio-DAEX25-Sound-Exciter-Pair-300-375) exciters glued under the top ($14 each, four), so the walnut is the speaker. A [Dayton BST-1](https://parts-express.com/Dayton-Audio-BST-1-High-Power-Pro-Tactile-Bass-Shaker-50-Watts-295-244) shaker on the ring ($59 to $80). A [Fosi TB10D](https://fosiaudio.com/pages/2-channel-amplifier-tb10d) amplifier ($60 to $80). | A small soundbar under one end |

## Power

| Load (estimate) | W |
| --- | --- |
| 55-in OLED showing a game board (LG rates the C5 at 133 W) | 100 to 130 |
| Center computer | 30 to 60 |
| 6 Raspberry Pis + 6 seat screens | 60 to 90 |
| Sound, fans | 10 to 20 |
| **Typical evening** | **about 250** |

| | Recommended | Alternative |
| --- | --- | --- |
| Battery | A flat 1.15 kWh LiFePO4 pack, 350 × 192 × 120 mm and about 10 kg, under the top in the long bay between the two north seats, where no knee reaches. Built from sixty 32700 cells (about 19 Wh each) with a BMS and a steel case. Estimate $300 to $500. | A commercial power station such as the [Anker SOLIX C1000 Gen 2](https://www.ankersolix.com/products/c1000-gen2) (1,024 Wh, $429 to $500 street). It is several times taller than the room under the top, so it would need a shelf where knees and feet go. |
| How long it lasts | **About 4 hours** at 250 W, by estimate: 1.15 kWh, less about 10 % lost in conversion. A brighter board or a louder evening shortens it. | Plug in at the east wall during a break to recharge. |
| Inverter | The OLED takes 120 V AC: a 300 W pure-sine inverter (estimate $100 to $200) in the south bay, beside the center computer | A future panel module run from DC |
| Charging | A charger beside the battery. Its lead goes to the east-wall outlet after the game and is then put away. | A cord during play: simpler and about $500 cheaper, but it crosses the walkway, which the room rules out ([dining room brief](https://github.com/derekbreden/shuffler/blob/main/docs/mark1-dining-room.md)) |

## Serviceability: changing a screen in twenty years

| Screen | How it comes out | What makes the next panel fit |
| --- | --- | --- |
| Center, Leaf | Four screws drop the hinged steel display tray from below. The TV lies on it, unplugs and lifts off. The glass, with its touch foil, stays in the table. | The bay is a fixed volume, 1260 × 740 × 60 mm, with an adjustable cradle. Any future 55-inch 16:9 panel (lit area 1210 × 680, the frit border's window) sits under the same glass; a thinner or thicker one only changes the cradle height. |
| Center, Turn | Two people unbolt the trunnion caps and lift the 46 kg slab out, then open the cassette's back. | The same bay inside the cassette |
| Seat screens | Each screen sits in a 3D-printed adapter frame behind its trim. Remove the trim and two screws, and the module (screen, Pi, cables) comes out. | Print a new adapter frame for whatever bar or slate exists then. The pocket in the walnut never changes. |
| Computers, battery | In the south and north bays under the top, on standard connectors | Pis and mini PCs are commodity parts. The table only needs Ethernet, HDMI and USB. |

## Parts with no good real example

- **Display-grade AG low-iron glass at 1236 × 706 × 8 mm:** sold only through quotes from
  optical glass fabricators. No US price was found.
- **A 13.3-in 2560 × 1440 touch slate**, as the spec asks: only 1920 × 1080 exists at this
  size with touch.
- **A 55-in OLED rated for face-up use at 4K:** none. The C-series is used outside its
  warranty conditions.
- **Prices for Visual Planet, Zytronic and Kinetrol parts:** quote only.
- **A flat 1 kWh LiFePO4 pack:** none found off the shelf that fits 120 mm under the top. It is built from cells.
- **A 9-in over-travel drawer runner** for the Slide's 232 mm travel from a 230 mm box: none was priced.
- **The Slide's tilting cradle and the Rise's 32° lean:** no off-the-shelf part does either
  motion. Both are simple custom parts (a cam slot, a printed cradle).

The checks behind the power and parts numbers are in [`sims/`](../sims/); run `python3 sims/cost_bom.py`.
