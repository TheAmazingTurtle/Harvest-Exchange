"""One player's farm: coins, seeds, warehouse and plots."""

from network.protocol import Reject

from ..config import CROP_NAMES, CROPS, MAX_GRID, START_COINS, START_GRID, UPGRADES
from .plot import Plot


class Farm:
    """A player's farm. Every change goes through an action method, which
    checks the rules, raises Reject when a request breaks them, and returns
    the messages to send back to the player.

    Farm does no locking itself: GameState holds its lock around every call."""

    def __init__(self, code, name):
        # Identity: the farm code is the key a player reconnects with.
        self._code = code
        self._name = name
        # Money and land. All MAX_GRID x MAX_GRID plots exist from the start;
        # only the top-left `grid` x `grid` square is usable.
        self._coins = START_COINS
        self._grid = START_GRID
        self._plots = [[Plot() for _ in range(MAX_GRID)] for _ in range(MAX_GRID)]  # [y][x]
        # Inventory: seeds to plant, and harvested crops in the warehouse.
        self._seeds = {c: 0 for c in CROP_NAMES}
        self._crops = {c: 0 for c in CROP_NAMES}
        self._upgrades_paid = 0         # counted in net worth
        # Connection state, used for reconnecting and for deleting old farms.
        self._conn = None               # Connection while online
        self._offline_since = None      # time.time() when the player left

    # ------------------------------------------------------------ status --

    @property
    def code(self):
        return self._code

    @property
    def name(self):
        return self._name

    @property
    def connection(self):
        """The player's Connection, or None while offline."""
        return self._conn

    @property
    def is_online(self):
        return self._conn is not None

    def connect(self, conn):
        """Attach a player's connection (new farm or reconnect)."""
        self._conn = conn
        self._offline_since = None

    def disconnect(self, when):
        """Mark the player offline; the keep timer starts at `when`."""
        self._conn = None
        self._offline_since = when

    def abandoned_before(self, cutoff):
        """True if the player has been offline since before `cutoff`."""
        return self._conn is None and self._offline_since < cutoff

    def net_worth(self, sell_price):
        """Coins plus the value of everything owned. `sell_price(crop)`
        gives the current market price of a crop."""
        # Planted crops count at the price of their seed.
        planted = sum(CROPS[p.crop]["seed"] for row in self._plots for p in row if p.crop)
        return (self._coins
                + sum(self._seeds[c] * CROPS[c]["seed"] for c in CROP_NAMES)   # seeds
                + sum(self._crops[c] * sell_price(c) for c in CROP_NAMES)      # warehouse
                + planted + self._upgrades_paid)

    # ----------------------------------------------------------- actions --

    def plant(self, x, y, seed, now):
        """Plant one `seed` at (x, y)."""
        plot = self._plot(x, y)
        # Check the plot first, then the seed, so the error names the real problem.
        if not plot.is_empty:
            raise Reject("plot is not empty")
        if self._seeds[seed] < 1:
            raise Reject(f"no {seed} seeds")
        plot.plant(seed, now)
        self._seeds[seed] -= 1
        return [plot.to_msg(x, y, now), self.inventory_msg()]

    def water(self, x, y, now):
        """Water the crop at (x, y)."""
        plot = self._plot(x, y)
        plot.water(now)
        return [plot.to_msg(x, y, now)]

    def harvest(self, x, y, now):
        """Move the ready crop at (x, y) into the warehouse (1 seed -> 1 crop)."""
        plot = self._plot(x, y)
        self._crops[plot.harvest()] += 1
        return [plot.to_msg(x, y, now), self.inventory_msg()]

    def buy_seeds(self, crop, qty):
        """Buy `qty` seeds at the crop's fixed seed price."""
        cost = CROPS[crop]["seed"] * qty
        self._spend(cost, f"not enough coins ({cost} needed)")
        self._seeds[crop] += qty
        return [self.inventory_msg()]

    def upgrade(self, now):
        """Grow the farm by one row and one column."""
        # Refuse when already at full size or when the player can't pay.
        if self._grid >= MAX_GRID:
            raise Reject(f"farm is already {MAX_GRID}x{MAX_GRID}")
        cost = UPGRADES[self._grid + 1]
        self._spend(cost, f"upgrade costs {cost} coins")
        self._upgrades_paid += cost
        self._grid += 1
        # Send the new plots: the new last row and last column.
        edge = self._grid - 1
        new_plots = [self._plots[y][x].to_msg(x, y, now)
                     for y in range(self._grid) for x in range(self._grid)
                     if x == edge or y == edge]
        return [self.inventory_msg()] + new_plots

    def sell(self, crop, qty, price):
        """Sell `qty` crops from the warehouse at today's rounded `price`."""
        if self._crops[crop] < qty:
            raise Reject(f"only {self._crops[crop]} {crop} in warehouse")
        self._crops[crop] -= qty
        self._coins += price * qty
        return [self.inventory_msg()]

    def ripen_plots(self, now):
        """Mark plots whose crop finished growing as ready. Returns their updates."""
        return [self._plots[y][x].to_msg(x, y, now)
                for y in range(self._grid) for x in range(self._grid)
                if self._plots[y][x].ripen(now)]

    # ---------------------------------------------------------- messages --

    def inventory_msg(self):
        """The INVENTORY message: coins, seeds, warehouse and farm size."""
        return {"type": "INVENTORY", "coins": self._coins, "seeds": dict(self._seeds),
                "crops": dict(self._crops), "grid": self._grid}

    def summary(self, now):
        """The farm's part of the WELCOME message."""
        return {
            "code": self._code, "name": self._name, "grid": self._grid,
            "plots": [self._plots[y][x].to_msg(x, y, now)
                      for y in range(self._grid) for x in range(self._grid)],
            "coins": self._coins, "seeds": dict(self._seeds), "crops": dict(self._crops),
        }

    # ----------------------------------------------------------- helpers --

    def _plot(self, x, y):
        """The plot at (x, y), or Reject if it is outside the usable grid."""
        if not 0 <= x < self._grid:
            raise Reject("bad x")
        if not 0 <= y < self._grid:
            raise Reject("bad y")
        return self._plots[y][x]

    def _spend(self, cost, reason):
        """Take `cost` coins, or Reject with `reason` if the player can't pay."""
        if self._coins < cost:
            raise Reject(reason)
        self._coins -= cost
