# The four games on the table

The center screen is shared and read from every side. Each seat has its own screen, which is
that player's hand on the far side of the board: choose there, and it happens in the center.
These pictures are the screens at one moment of each game, drawn by the code in
[`web/screens/`](../web/screens/) and exported to [`screens/png/`](../screens/png/).

**House style.** True black around rich, dark fields (felt, sea, walnut), brass linework, ivory
cards and tiles. The six players keep one colour in every game:

| Seat | 0 south-west | 1 south-east | 2 east | 3 north-east | 4 north-west | 5 west |
| --- | --- | --- | --- | --- | --- | --- |
| Player | Ada | Ben | Cal | Dot | Eve | Finn |
| Colour | Garnet | Lapis | Saffron | Jade | Plum | Pearl |

**Reading from every side.** Each player's plate (name, score, whose turn) sits on the edge of
the center screen nearest their seat and faces them; it lies in the strip their own seat screen
may hide from them, so it is for the others to read, and it never holds a control. Board text
faces the nearest edge. Counts, dice, pips and suits are chosen to read from any side, and a 6
or 9 that stands alone carries a bar beneath it.

**Sizes.** Seated eyes see the center 52° to 77° off straight-on
([ergonomics, section 5](ergonomics.md)), so what everyone must read is drawn large: plate
scores and cash about 25 mm tall and at least 20 mm in from the edge, player names 19 mm, army
counts 16 mm, letters on tiles about 16 mm, the trump 66 mm with the bid inside it, card indices
15 mm, dice 26 to 34 mm, the latest Tycoon event 22 mm. Names only the nearest players need (a
region, a street) stay small. Nothing but a seat's own plate sits in the 70 mm strip in front of
it, and each board stays about 75 mm or more from the long edges.

**Life.** Every screen takes a time `t` in seconds; `t = 0` is the still shown here, and each
game loops calmly from it: in Pitch the trick plays out (Dot's ace eases in and takes it, then
the trick replays from Ben's lead) and the turn marker moves with it; in Conquest the dice
tumble every ten seconds and the two counts change; in Tycoon Ben's token walks its seven
spaces again; in Crosswords the turn passes round the four players and the tiles turn, one after
another, to face whoever's turn it is. (No new words are played in that loop.)

## 13-Point Pitch

![Pitch, center screen](../screens/png/pitch/center.png)

![Pitch, Dot's slate: her hand, with the ace under her thumb](../screens/png/pitch/slate-3.png)

**Seats:** four players on the long sides (0, 1, 3, 4); partners sit diagonally, Ada with Dot,
Ben with Eve. The end seats watch. Six can play as three pairs.

**On the center:** a felt table with the trick in the middle, each card in front of the player
who played it and facing them. The trump suit sits in a brass ring whose lettering (trump, bid,
bidder) runs around it to read from any side. Around it, the thirteen points of the hand as
tokens: filled in a team's two colours once taken, ringed while in the trick. The score track
runs around the felt like a cribbage board, one hole per point to 52, with a peg for each team.
Each team's tricks this hand lie at an end.

**On your seat:** your hand, fanned so every corner index shows. Cards you may play are raised
and lit; the rest are dimmed; the card under your thumb grows. Tap a lit card (or slide it up)
to play it, and it eases into your place in the center. The slate also shows the trick as you
see it from your chair and, beside your hand, the last trick and who took it, the thirteen
points with the ones taken so far filled in your team's colours, and your partner.

**Rules (the defaults shown).** 54 cards: a standard deck and two jokers, marked high and low.
Nine cards each; one round of bids from the dealer's left, 5 to 13, or shoot the moon. The high
bidder names trump, takes the remaining cards, and everyone discards to six. The bidder leads
trump. Trump ranks A K Q J, off-jack (the jack of the same colour), high joker, low joker, 10
down to 3, off-three, 2. Points: High, Low, Jack, Off-Jack, each Joker and the Ten score 1; the
Three and the Off-Three score 3; thirteen in all. A bidder who falls short loses the bid.
First team to 52 wins. Sources:
[Trickster Cards, Pitch rules](https://500.trickstercards.com/help/pitch-rules/) (the 13-point
variation: High, Low, Jack, Off-Jack, both Jokers, 10, 3 and Off-3; game to 52) and
[Pitch on Wikipedia](https://en.wikipedia.org/wiki/Pitch_(card_game)) (the ten-point family it
grows from).

## Conquest

![Conquest, center screen](../screens/png/conquest/center.png)

![Conquest, Cal's slate: the border he is attacking across](../screens/png/conquest/slate-2.png)

**Seats:** two to six, any seats.

**On the center:** five invented lands (Northmarch, Saltreach, Cindral, Oriel, Lanthorn) in a
dark sea, 21 regions tinted by owner, each with its army count. Dashed sea lanes join the lands.
A battle shows as an arrow across a glowing border, with the last roll beside it facing the
attacker: attacker's dice above, defender's below, an arrow on each pair pointing to the loser.

**On your seat:** a close-up of the border you are fighting over, turned to your point of view,
with Attack (3 dice), Blitz and Stop; the defender gets Defend with 2 dice or 1. Below, your
cards (tower, ship, sun) and the armies you place next turn. When it is not your fight, tap any
land in the center to see it up close here.

**Turn:** place reinforcements (tap your lands on your screen or within reach in the center),
attack across borders and sea lanes, then move once. Trade three cards alike or one of each for
armies. Holding a whole land adds its bonus.

## Tycoon

![Tycoon, center screen](../screens/png/tycoon/center.png)

![Tycoon, Finn's slate: Dot's offer for Orchard Rise](../screens/png/tycoon/slate-5.png)

**Seats:** two to six, any seats.

**On the center:** a ring of 36 spaces in an invented harbor town, each side reading from its
own edge, each with a small engraved scene in brass (a terrace for the lanes, a crane for the
wharves, an observatory for the heights, a ferry, a tram, an ice house, a windmill, and a scene
for each corner): eight colour groups of lots, two ferries, two tram stops, the Ice House and the
Windmill, Ledger cards, two tolls, and four corners (Harbor Gate, Customs House, Night Market,
Patrol Boat). Houses stand on the colour bands; each token waits beside its space on a thread of
its colour. Inside the ring: the dice, the Ledger deck and the bank, and the latest event written
twice, once for each long side, with coins running from payer to payee.

**On your seat:** your cash and worth, your deeds, and whatever needs you: an offer to accept or
decline, a rent receipt with a shortcut to build, or End turn and Trade when it is yours. Offers
are private between the two seats; the center only says one is waiting.

**Turn:** roll in the center or on your seat; buy what you land on, pay rent on what others own,
build when you hold a whole group, trade at any time.

## Crosswords

![Crosswords, center screen](../screens/png/words/center.png)

![Crosswords, Ada's slate: ZERO placed as a preview, with its score](../screens/png/words/slate-0.png)

**Seats:** two to four, on the long sides (0, 1, 3, 4).

**On the center:** a 19 × 13 grid, wider than tall to suit the screen, with its own bonus
pattern (rings for word bonuses, diamonds for letter bonuses; the count is the multiplier) and
a star at the middle. The last word is haloed in its player's colour. The tiles turn to face
whoever's turn it is. At each end, the tile bag and a key to the bonus squares.

**On your seat:** your rack. Drag tiles out to build a word; the slate shows the board close up
with your tiles as a preview, the score, and Play or Recall. When you play, the tiles appear in
the center.

**Every word on the board is real.** `node screens/check-words.mjs` reads the same grid the
board is drawn from, lists every run of two or more tiles across and down (with and without
the word being placed), and checks each against `/usr/share/dict/words`.

**Letter values:** A E I N O R S T 1; D L U 2; C G H M P 3; B F W Y 4; K V 5; J X 7; Q Z 9.

## Idle

![The center screen with no game](../screens/png/idle/center.png)

With no game, the center shows the table's mark (the table, its screen and its six seats in
their colours) and the four games, each line facing one side. An empty seat shows the mark and
a button to join.

## Exporting

```sh
python3 screens/export.py            # all 4 games and idle: screens/png/<game>/center.png,
                                     # bar-<seat>.png, slate-<seat>.png
python3 screens/export.py pitch      # one game
python3 screens/export.py --sheets DIR --t 5   # review frames at t = 5 s, into DIR only
```

It serves the repository on a local port, opens [`screens/export.html`](../screens/export.html)
in one headless Chrome that draws every screen at `t = 0`, saves the PNGs, and closes Chrome.
