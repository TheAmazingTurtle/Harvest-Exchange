"""The shared supply-and-demand market."""

from ..config import (CROP_NAMES, CROPS, HISTORY_DAYS, K, PRICE_MAX_FACTOR,
                     PRICE_MIN_FACTOR)


def is_fixed_price(crop):
    """True for a crop outside the market (grass): its price never changes."""
    return CROPS[crop].get("fixed_price", False)


# Crops whose price follows supply and demand.
MARKET_CROPS = [c for c in CROP_NAMES if not is_fixed_price(c)]


class Market:
    """Sell prices for every crop, shared by all players.

    During a day, every sale adds to that crop's supply S. At day end each
    market crop's price moves by how far S ended up from the day's demand D:

        new_price = old_price * (1 + K * (D - S) / D)

    clamped to [PRICE_MIN_FACTOR, PRICE_MAX_FACTOR] x base sell price. Then
    demand consumes supply, and max(0, S - D) carries over to the next day.

    Fixed-price crops (grass) keep their base sell price forever and are left
    out of supply and the day-end update.

    Prices are stored as floats so small daily changes add up; players see,
    and are paid, the price rounded to whole coins."""

    def __init__(self):
        # Every crop starts at its base sell price; market crops start with no supply.
        self._prices = {c: float(CROPS[c]["sell"]) for c in CROP_NAMES}
        self._supply = {c: 0.0 for c in MARKET_CROPS}
        # Price history for the client's graph starts with the base price.
        self._history = {c: [CROPS[c]["sell"]] for c in CROP_NAMES}

    def price(self, crop):
        """Today's price in whole coins: what players see and are paid."""
        return int(round(self._prices[crop]))

    def prices(self):
        """Today's rounded price for every crop."""
        return {c: self.price(c) for c in CROP_NAMES}

    def history(self):
        """A copy of the recent daily prices, oldest first."""
        return {c: list(days) for c, days in self._history.items()}

    def record_sale(self, crop, qty):
        """A player sold `qty` units: they join today's supply. Fixed-price
        crops have no supply, so their sales are not counted."""
        if not is_fixed_price(crop):
            self._supply[crop] += qty

    def close_day(self, weekday, players):
        """Update every market price for the day that just ended.

        `weekday` is 0 (Mon) to 6 (Sun); `players` is the number of connected
        players (at least 1). Returns each market crop's demand and supply
        for the DAY_END report."""
        report = {}
        for c in MARKET_CROPS:
            d = self.demand(c, weekday, players)
            s = self._supply[c]

            # Shortage (S < D) raises the price, oversupply (S > D) lowers it.
            new_price = self._prices[c] * (1 + K * (d - s) / d)

            # Keep the price between the floor and the ceiling.
            lo, hi = self._bounds(c)
            self._prices[c] = max(lo, min(hi, new_price))

            # Demand consumes supply; whatever is left carries into tomorrow.
            self._supply[c] = max(0.0, s - d)

            # Report the day.
            report[c] = {"demand": round(d, 2), "supply": round(s, 2)}

        # Every crop's rounded price goes into the history, fixed ones included.
        for c in CROP_NAMES:
            self._history[c] = (self._history[c] + [self.price(c)])[-HISTORY_DAYS:]
        return report

    @staticmethod
    def demand(crop, weekday, players):
        """Daily demand D = base demand x weekday multiplier x players."""
        info = CROPS[crop]
        return info["base_demand"] * info["demand_mult"][weekday] * players

    @staticmethod
    def _bounds(crop):
        """The lowest and highest price allowed for a crop."""
        base = CROPS[crop]["sell"]
        return base * PRICE_MIN_FACTOR, base * PRICE_MAX_FACTOR
