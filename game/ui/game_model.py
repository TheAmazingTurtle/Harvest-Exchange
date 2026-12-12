"""The client's copy of the game, built from server messages."""

from .settings import HISTORY_DAYS


class GameModel:
    """What the server has told this client about its farm and the market.
    Screens only read it. Only apply() changes it, with a server message."""

    def __init__(self):
        self._reset()

    def _reset(self):
        """Forget everything (before a new WELCOME)."""
        # The player's farm.
        self._code = self._name = ""
        self._grid = 2
        self._plots = {}                # (x, y) -> PLOT_UPDATE fields
        self._coins = 0
        self._seeds, self._crops = {}, {}
        # Market and crop data, all from the server.
        self._prices, self._history = {}, {}
        self._crops_info, self._upgrades = {}, {}
        # The world clock.
        self._day, self._weekday = 1, "Mon"
        self._tick, self._day_tick, self._day_ticks = 0, 0, 60
        self._players_online, self._leaderboard = 0, []

    # ----------------------------------------------------------- updates --

    def apply(self, msg):
        """Update the model from one server message."""
        t = msg.get("type")
        if t == "WELCOME":
            # Full state after joining: replace everything.
            self._reset()
            self._code, self._name, self._grid = msg["code"], msg["name"], msg["grid"]
            for p in msg["plots"]:
                self._plots[(p["x"], p["y"])] = p
            self._coins, self._seeds, self._crops = msg["coins"], msg["seeds"], msg["crops"]
            self._day, self._weekday = msg["day"], msg["weekday"]
            self._tick, self._day_tick, self._day_ticks = msg["tick"], msg["day_tick"], msg["day_ticks"]
            self._prices, self._history = msg["prices"], msg["price_history"]
            self._crops_info = msg["crops_info"]
            # JSON object keys are strings; grid sizes are used as numbers.
            self._upgrades = {int(k): v for k, v in msg["upgrades"].items()}
            self._players_online, self._leaderboard = msg["players_online"], msg["leaderboard"]
        elif t == "PLOT_UPDATE":
            # One plot changed.
            self._plots[(msg["x"], msg["y"])] = msg
        elif t == "INVENTORY":
            # Coins, seeds, warehouse or farm size changed.
            self._coins, self._seeds, self._crops = msg["coins"], msg["seeds"], msg["crops"]
            self._grid = msg["grid"]
        elif t == "TICK":
            # The clock moved on.
            self._tick, self._day_tick = msg["tick"], msg["day_tick"]
        elif t == "DAY_END":
            # New day: new prices (also appended to the graph history).
            self._day, self._weekday = msg["day"], msg["weekday"]
            self._players_online, self._leaderboard = msg["players_online"], msg["leaderboard"]
            for c, p in msg["prices"].items():
                self._history[c] = (self._history.get(c, []) + [p])[-HISTORY_DAYS:]
                self._prices[c] = p

    # ------------------------------------------------------------ player --

    @property
    def code(self):
        return self._code

    @property
    def name(self):
        return self._name

    @property
    def coins(self):
        return self._coins

    @property
    def grid(self):
        return self._grid

    def plot(self, x, y):
        """The last PLOT_UPDATE for (x, y), or None if the plot is unknown."""
        return self._plots.get((x, y))

    def ticks_left(self, plot):
        """Ticks until a growing plot is ready."""
        return max(0, plot["ready_at"] - self._tick)

    def growth_fraction(self, plot):
        """How far a growing plot is from planted (0) to ready (1)."""
        total = self.growth_ticks(plot["crop"])
        return max(0.0, min(1.0, 1 - self.ticks_left(plot) / total))

    def recently_watered(self, plot):
        """True while the plot's watering cooldown is running."""
        return self._tick < plot["water_ready_at"]

    def can_water(self, plot):
        return self._tick >= plot["water_ready_at"]

    def seeds(self, crop):
        """Seeds of `crop` the player owns."""
        return self._seeds.get(crop, 0)

    def stored(self, crop):
        """Harvested `crop` in the warehouse."""
        return self._crops.get(crop, 0)

    def owned_seeds(self):
        """Crops the player has at least one seed of."""
        return [c for c in self._crops_info if self.seeds(c) > 0]

    def next_upgrade_cost(self):
        """Cost of the next farm size, or None when the farm is at full size."""
        return self._upgrades.get(self._grid + 1)

    # ------------------------------------------------------------- crops --
    # Everything here comes from WELCOME's crops_info.

    @property
    def crop_names(self):
        return list(self._crops_info)

    def seed_price(self, crop):
        return self._crops_info[crop]["seed"]

    def growth_ticks(self, crop):
        return self._crops_info[crop]["growth"]

    def is_fixed_price(self, crop):
        """True for a crop outside the market (grass): its price never changes."""
        return self._crops_info[crop].get("fixed_price", False)

    def demand_mult(self, crop):
        """The crop's demand multiplier for each weekday, Mon..Sun
        (empty for a fixed-price crop, which has no demand)."""
        return list(self._crops_info[crop].get("demand_mult", []))

    def price(self, crop):
        """Today's market price, or None before the first WELCOME."""
        return self._prices.get(crop)

    def history(self):
        """A copy of the recent daily prices per crop, oldest first."""
        return {c: list(days) for c, days in self._history.items()}

    # ------------------------------------------------------------- world --

    @property
    def tick(self):
        return self._tick

    @property
    def day(self):
        return self._day

    @property
    def weekday(self):
        return self._weekday

    @property
    def day_tick(self):
        """Ticks since today started."""
        return self._day_tick

    @property
    def day_ticks(self):
        """Ticks in one day."""
        return self._day_ticks

    @property
    def players_online(self):
        return self._players_online

    @property
    def leaderboard(self):
        """A copy of the leaderboard rows (name, worth, online)."""
        return [dict(row) for row in self._leaderboard]
