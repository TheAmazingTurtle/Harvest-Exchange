"""Game settings and balance values.

Every game number lives here. Other modules import these names instead of
using literal numbers, so the game can be rebalanced by editing this file only.
Network settings (addresses, ports, buffer sizes) are in network/config.py.
"""

# --- clock ------------------------------------------------------------------
TICK_SECONDS = 1.0          # real seconds per tick (overridable with --tick)
DAY_TICKS = 60              # ticks per in-game day
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]   # day 1 is Monday

# --- farm and economy -------------------------------------------------------
START_COINS = 100           # coins a new farm starts with
START_GRID = 2              # a new farm is 2x2 plots
UPGRADES = {3: 100, 4: 300, 5: 700}   # grid size -> cost of upgrading to it
MAX_GRID = 5                # largest farm size

# --- watering ---------------------------------------------------------------
WATER_BONUS = 10            # ticks removed from a crop's remaining growth
WATER_COOLDOWN = 15         # ticks between waterings of the same plot

# --- market: day-end price update -------------------------------------------
# new_price = old_price * (1 + K * (D - S) / D), then clamped to
# [PRICE_MIN_FACTOR, PRICE_MAX_FACTOR] x the crop's base sell price.
K = 0.2                     # price sensitivity
PRICE_MIN_FACTOR = 0.5      # floor   = 50 % of base sell price
PRICE_MAX_FACTOR = 2.0      # ceiling = 200 % of base sell price
HISTORY_DAYS = 14           # daily price points kept for the client's graph

# --- accounts and request limits --------------------------------------------
KEEP_SECONDS = 300          # keep an offline farm for 5 minutes
CODE_LEN = 6                # length of a farm code
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"   # no 0/O, 1/I: easy to read aloud
MAX_QTY = 999               # largest quantity in one BUY or SELL
MAX_NAME = 16               # longest player name
LEADERBOARD_SIZE = 10       # rows sent in the leaderboard

# --- crops ------------------------------------------------------------------
# seed         fixed seed price (coins)
# sell         base sell price: the starting market price and the base of the clamp
# growth       ticks from planting to harvestable
# base_demand  units one player's market wants per day (float)
# demand_mult  weekday demand multipliers, Mon..Sun
#
# fixed_price  optional; True = the crop is outside the market: its price never
#              changes, sales do not count as supply, and it has no demand
#              fields
#
# Seed price is 60 % of base sell price for every market crop, so at base price
# each earns the same profit per plot per tick: (sell - seed) / growth = 0.25.
# Keep that relationship when changing these numbers.
#
# Grass is the safety net against a soft lock: a player with no seeds and no
# coins (for example right after an upgrade) can always plant free grass and
# sell it at a fixed price. Its profit, 3 / 30 = 0.1 per plot per tick, is well
# below the market crops, so it is only worth growing to get back on your feet.
CROPS = {
    "grass": {
        "seed": 0, "sell": 3, "growth": 30, "fixed_price": True,
    },
    "leek": {
        "seed": 18, "sell": 30, "growth": 48, "base_demand": 4.0,
        "demand_mult": [1.5, 1.5, 0.75, 0.75, 0.75, 0.75, 0.75],     # high Mon, Tue
    },
    "onion": {
        "seed": 36, "sell": 60, "growth": 96, "base_demand": 2.0,
        "demand_mult": [0.75, 0.75, 1.5, 1.5, 0.75, 0.75, 0.75],     # high Wed, Thu
    },
    "potato": {
        "seed": 54, "sell": 90, "growth": 144, "base_demand": 1.5,
        "demand_mult": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],          # steady all week
    },
    "strawberry": {
        "seed": 90, "sell": 150, "growth": 240, "base_demand": 1.0,
        "demand_mult": [0.5, 0.5, 0.5, 0.5, 0.5, 2.5, 2.5],          # weekend luxury
    },
}
CROP_NAMES = list(CROPS)    # crop names in display order
