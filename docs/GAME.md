# Harvest Exchange — game component

This document covers the game side of the project: the rules, the balance
values, and the client's art. The networking side is in the [README](../README.md).

## Controls

| Farm screen | | Market screen | |
|---|---|---|---|
| W A S D / click | select plot | Buy 1 / Buy 5 | buy seeds |
| Q / E or click a side slot | rotate the seed in hand (only owned seeds) | Sell 1 / Sell all | sell from warehouse |
| P | plant | Upgrade button | grow the farm |
| R | water | Esc or M | back to farm |
| H | harvest | | |
| M | open market | | |

On a plot, the number is ticks until ready. A blue dot means it can be watered now;
darker soil means it was watered recently (cooldown running).

The start screen has two buttons (Left / Right and Enter, or click):
**New session** asks for a name and starts a new farm; **Reconnect** asks for
the farm code shown after joining. Both forms also take the server address, and
Esc goes back. If the connection drops mid-game, the client opens the Reconnect
form with the code already filled in.

The **Copy** button next to the farm code in the top bar puts the code on the
clipboard; **Ctrl+V** pastes into any field of the start screen's forms.

## Values used

Every value below lives in `game/config.py`.

### Clock

| Setting | Value |
|---|---|
| Tick length | 1 s. `--tick` overrides it |
| Day length | 60 ticks |
| Week | Mon → Sun, repeating. Day 1 is Monday |
| `TICK` broadcast | every tick, to every online player |

### Crops

1 tick = 1 second, 1 day = 60 ticks, 1 seed → 1 crop.

| Crop | Seed (fixed) | Base sell | Growth (ticks) | Base demand / player / day | Price floor (0.5×) | Price ceiling (2.0×) |
|---|---|---|---|---|---|---|
| Grass | **0** | 3 (fixed) | 30 | — | — | — |
| Leek | 18 | 30 | 48 | 4 | 15 | 60 |
| Onion | 36 | 60 | 96 | 2 | 30 | 120 |
| Potato | 54 | 90 | 144 | 1.5 | 45 | 180 |
| Strawberry | 90 | 150 | 240 | 1 | 75 | 300 |

**Grass** prevents a soft lock. A player with no seeds and no coins, for example
right after spending everything on an upgrade, can always plant free grass and sell
it. Grass is outside the market: its price never changes, its sales are not counted
as supply, and it has no demand. It earns 3 / 30 = 0.1 per plot per tick, so it
only helps a player recover; it is never better than a market crop at base price.

For the market crops, seed price is 60 % of base sell price. At base price, each crop
therefore earns the same profit per plot per tick: `(sell − seed) / growth = 0.25`.
Keep this relationship when changing the numbers.

**Weekday demand multipliers** (market crops only)

| Crop | Mon | Tue | Wed | Thu | Fri | Sat | Sun |
|---|---|---|---|---|---|---|---|
| Leek | 1.5 | 1.5 | 0.75 | 0.75 | 0.75 | 0.75 | 0.75 |
| Onion | 0.75 | 0.75 | 1.5 | 1.5 | 0.75 | 0.75 | 0.75 |
| Potato | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| Strawberry | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 2.5 | 2.5 |

**Watering**

| Setting | Value |
|---|---|
| Watering | −10 ticks of remaining growth |
| Water cooldown | 15 ticks per plot |
| First watering | Allowed right after planting |
| Watering past zero | Crop becomes ready immediately |

### Market

| Setting | Value |
|---|---|
| Crops | Leek, onion, potato, strawberry. Grass has a fixed price and is not part of the market |
| Daily demand `D` | `base demand × weekday multiplier × connected players`, as a float |
| Players used in `D` | Connected count at day end, **minimum 1** (prevents `D = 0`) |
| Supply `S` | Everything sold that day plus leftover supply from earlier days |
| Price update | `p_new = p_old × (1 + k·(D−S)/D)`, **k = 0.2**. Shortage raises the price, oversupply lowers it |
| Clamp | `p_new` is kept within **0.5×** and **2.0×** the base sell price |
| Supply carry-over | After the update, `S_next = max(0, S − D)` |
| Price storage | Kept as a float, so small changes add up. Players see and are paid `round(price)` |
| Sale | Paid instantly at today's rounded price. Crops go into supply |
| Price history | Last **14** days |

There is no limit on how far a price moves in one day, other than the clamp.
With supply at 5× demand or more, the formula reaches the floor in one day. A big
sale also carries over, keeping the price low on the following days.

### Farm and accounts

| Setting | Value |
|---|---|
| Starting coins | **100** |
| Starting grid | 2×2 |
| Starting seeds | none |
| Upgrades | 3×3 = 100, 4×4 = 300, 5×5 = 700 coins. New plots are empty |
| Plot states | `empty → growing → ready` |
| Farm code | 6 characters from `A–Z, 2–9` without `0 O 1 I` (easy to read aloud) |
| Name | Up to 16 characters. Defaults to "Farmer". Names need not be unique |
| Offline keep time | 300 s (5 min). Starts on `QUIT` *or* a dropped connection |
| Code already online | Rejected with `ERROR` |
| Max quantity per BUY/SELL | 999 |

### Leaderboard (stretch goal, implemented)

`net worth = coins + seeds × seed price + warehouse crops × current sell price + planted crops × seed price + upgrade costs paid`.
The top 10 by net worth, including offline farms that are still kept, are sent in
`WELCOME` and in every `DAY_END`.

## Code design

**Encapsulation.** Every class keeps its data in `_private` attributes. Other
classes read it through properties and change it only through methods, such as
`Farm.plant()` or `Market.record_sale()`. Those methods check the rules and raise
`Reject` when a request is not allowed. On the server, only `GameState` holds the
lock, and every public method takes it, so no other code can touch shared data
without it. On the client, only `GameModel.apply()` changes the game state, and
always with a server message.

## Client art

### Font (`assets/m5x7.ttf`)

All text uses the m5x7 pixel font (see `CREDIT.md`). A pixel font is only sharp at
multiples of its design size, so `FONT_SIZES` in `game/ui/settings.py` uses 32 px for
text and 48 px for the title, drawn without antialiasing. `Painter.text()` places
text by its capital letters rather than the font's padded line box, so layouts
line up with the visible letters.

### Sprites (`assets/`)

`Spring_Crops.png` is a grid of 16×16 cells. Crop rows are listed in
`CROP_SHEETS` at the top of `game/ui/crop_sprites.py` (`{sheet file: {row: crop}}`).
To add a crop or a sheet, add an entry there. In each crop row, columns 0–6 are the
growth stages, column 7 is the seed packet and column 8 is the harvested crop.
Columns 9–13 are not loaded. Empty stage cells are skipped, so potato has 7 stages
and the other crops have 6. The last stage is shown only when the crop is ready.
Crops made from cells picked anywhere on a sheet are listed in `PICKED_CROPS`.
Grass is one of them: it uses leek's seed-in-soil sprite as its seed icon, leek's
3rd–5th growth sprites as its stages, and the last of those as its harvested icon.
Sprites are enlarged 4× on plots and 2× for icons, with nearest-neighbour scaling
so the pixel art stays sharp.
