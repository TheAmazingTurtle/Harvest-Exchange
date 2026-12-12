"""One square of farmland."""

from network.protocol import Reject

from ..config import CROPS, WATER_BONUS, WATER_COOLDOWN

# The three states a plot can be in.
EMPTY, GROWING, READY = "empty", "growing", "ready"


class Plot:
    """A plot goes empty -> growing -> ready -> empty.

    Times are stored as absolute tick numbers (`ready_at`, `water_ready_at`),
    so a growing plot needs no update every tick: the clock only checks
    whether `ready_at` has been reached."""

    def __init__(self):
        self._clear()

    def _clear(self):
        """Reset to an empty plot."""
        self._crop = None
        self._state = EMPTY
        self._ready_at = 0          # tick the crop becomes ready
        self._water_ready_at = 0    # tick watering is allowed again

    @property
    def crop(self):
        """Name of the crop on the plot, or None when empty."""
        return self._crop

    @property
    def is_empty(self):
        return self._state == EMPTY

    def plant(self, crop, now):
        """Put a seed in the ground. It is ready `growth` ticks from now."""
        if self._state != EMPTY:
            raise Reject("plot is not empty")
        self._crop, self._state = crop, GROWING
        self._ready_at = now + CROPS[crop]["growth"]
        self._water_ready_at = now              # first watering allowed at once

    def water(self, now):
        """Remove WATER_BONUS ticks of remaining growth; then a cooldown starts."""
        # Only a growing crop can be watered, and not during the cooldown.
        if self._state != GROWING:
            raise Reject("nothing growing there")
        if now < self._water_ready_at:
            raise Reject(f"water cooldown: {self._water_ready_at - now} ticks left")
        # Move the ready time earlier (never into the past) and start the cooldown.
        self._ready_at = max(now, self._ready_at - WATER_BONUS)
        self._water_ready_at = now + WATER_COOLDOWN
        # Watering past zero makes the crop ready immediately.
        self.ripen(now)

    def harvest(self):
        """Empty a ready plot and return the crop that was on it."""
        if self._state != READY:
            raise Reject("crop is not ready")
        crop = self._crop
        self._clear()
        return crop

    def ripen(self, now):
        """Mark a fully grown crop as ready. Returns True if that happened."""
        if self._state == GROWING and now >= self._ready_at:
            self._state = READY
            return True
        return False

    def to_msg(self, x, y, now):
        """The PLOT_UPDATE message describing this plot at grid position (x, y)."""
        return {
            "type": "PLOT_UPDATE", "x": x, "y": y, "crop": self._crop,
            "state": self._state,
            "growth": max(0, self._ready_at - now) if self._state == GROWING else 0,
            "ready_at": self._ready_at, "water_ready_at": self._water_ready_at,
        }
