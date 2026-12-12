"""All shared game data, behind one lock."""

import random
import threading
import time

from network.log import log
from network.protocol import Reject

from ..config import (CODE_ALPHABET, CODE_LEN, CROP_NAMES, CROPS, DAY_TICKS, KEEP_SECONDS,
                     LEADERBOARD_SIZE, UPGRADES, WATER_COOLDOWN, WEEKDAYS)
from .farm import Farm
from .market import Market

# Crop fields sent to clients in WELCOME, so the client hard-codes no crop data.
# A field a crop does not have (grass has no demand) is simply left out.
PUBLIC_CROP_FIELDS = ("seed", "sell", "growth", "base_demand", "demand_mult", "fixed_price")


class GameState:
    """The clock, every farm, and the market.

    Every public method takes the lock itself and returns plain messages, so
    no other code can reach shared data without holding the lock. Methods
    for player requests raise Reject when a request breaks the rules."""

    def __init__(self):
        self._lock = threading.Lock()   # guards everything below
        self._tick = 0                  # ticks since the server started
        self._day = 1                   # current in-game day; day 1 is Monday
        self._farms = {}                # farm code -> Farm
        self._market = Market()

    # ----------------------------------------------------------- players --

    def join(self, conn, name, code):
        """Start a new farm (no code) or reconnect to a kept one.
        Returns (farm, WELCOME message)."""
        with self._lock:
            if code:
                # Reconnect: the code must exist and must not be in use.
                farm = self._farms.get(code)
                if farm is None:
                    raise Reject("unknown farm code")
                if farm.is_online:
                    raise Reject("farm code already in use")
            else:
                # New player: create a farm under a fresh code.
                farm = Farm(self._new_code(), name)
                self._farms[farm.code] = farm
            farm.connect(conn)
            return farm, self._welcome(farm)

    def leave(self, farm):
        """Mark a player offline. Their farm is kept for KEEP_SECONDS."""
        with self._lock:
            farm.disconnect(time.time())

    # ---------------------------------------------------------- requests --
    # Each request runs under the lock at the current tick and returns the
    # replies for the player who sent it.

    def plant(self, farm, x, y, seed):
        with self._lock:
            return farm.plant(x, y, seed, self._tick)

    def water(self, farm, x, y):
        with self._lock:
            return farm.water(x, y, self._tick)

    def harvest(self, farm, x, y):
        with self._lock:
            return farm.harvest(x, y, self._tick)

    def buy_seeds(self, farm, crop, qty):
        with self._lock:
            return farm.buy_seeds(crop, qty)

    def upgrade(self, farm):
        with self._lock:
            return farm.upgrade(self._tick)

    def sell(self, farm, crop, qty):
        """Pay the player today's rounded price; the crops join market supply."""
        with self._lock:
            replies = farm.sell(crop, qty, self._market.price(crop))
            self._market.record_sale(crop, qty)
            return replies

    # ------------------------------------------------------------- clock --

    def advance(self):
        """Run one tick. Returns (connection, message) pairs, which the
        caller sends after this method returns and the lock is free."""
        with self._lock:
            self._tick += 1
            now = self._tick
            outbox = []

            # Crops that finished growing become ready; tell their online owners.
            for farm in self._farms.values():
                updates = farm.ripen_plots(now)
                if farm.is_online:
                    outbox += [(farm.connection, msg) for msg in updates]

            # Every online player gets the tick, for the day bar and countdowns.
            online = self._online()
            tick_msg = {"type": "TICK", "tick": now, "day_tick": now % DAY_TICKS}
            outbox += [(f.connection, tick_msg) for f in online]

            # At the end of each day, update the market and tell everyone.
            if now % DAY_TICKS == 0:
                day_msg = self._end_day()
                outbox += [(f.connection, day_msg) for f in online]
                log(f"day {day_msg['day']} ({day_msg['weekday']}) prices {day_msg['prices']}")

            # Delete farms whose players have been gone too long.
            self._remove_abandoned()
            return outbox

    # ----------------------------------------------------------- helpers --
    # The caller of each helper already holds the lock.

    @property
    def _weekday(self):
        """Today as 0 (Mon) to 6 (Sun)."""
        return (self._day - 1) % 7

    def _online(self):
        """Farms whose players are connected right now."""
        return [f for f in self._farms.values() if f.is_online]

    def _new_code(self):
        """A random farm code that no farm uses yet."""
        while True:
            code = "".join(random.choice(CODE_ALPHABET) for _ in range(CODE_LEN))
            if code not in self._farms:
                return code

    def _leaderboard(self):
        """The top farms by net worth, including offline farms still kept."""
        rows = [{"name": f.name, "worth": f.net_worth(self._market.price), "online": f.is_online}
                for f in self._farms.values()]
        rows.sort(key=lambda r: r["worth"], reverse=True)
        return rows[:LEADERBOARD_SIZE]

    def _end_day(self):
        """Close the market for today, move to the next day, and return DAY_END."""
        # D uses the number of connected players, at least 1 so D is never 0.
        players = max(1, len(self._online()))
        report = self._market.close_day(self._weekday, players)
        self._day += 1
        return {"type": "DAY_END", "day": self._day, "weekday": WEEKDAYS[self._weekday],
                "prices": self._market.prices(), "players_online": len(self._online()),
                "market": report, "leaderboard": self._leaderboard()}

    def _remove_abandoned(self):
        """Delete farms that have been offline longer than KEEP_SECONDS."""
        cutoff = time.time() - KEEP_SECONDS
        for code in [c for c, f in self._farms.items() if f.abandoned_before(cutoff)]:
            log(f"deleting abandoned farm {self._farms[code].name} [{code}]")
            del self._farms[code]

    def _welcome(self, farm):
        """The WELCOME message: the player's farm plus everything about the
        world the client needs to draw it (clock, prices, crop data)."""
        return {
            "type": "WELCOME", **farm.summary(self._tick),
            "day": self._day, "weekday": WEEKDAYS[self._weekday],
            "tick": self._tick, "day_tick": self._tick % DAY_TICKS, "day_ticks": DAY_TICKS,
            "prices": self._market.prices(), "price_history": self._market.history(),
            "crops_info": {c: {k: CROPS[c][k] for k in PUBLIC_CROP_FIELDS if k in CROPS[c]}
                           for c in CROP_NAMES},
            "upgrades": UPGRADES, "water_cooldown": WATER_COOLDOWN,
            "players_online": len(self._online()), "leaderboard": self._leaderboard(),
        }
