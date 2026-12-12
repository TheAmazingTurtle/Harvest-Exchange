"""The game clock: advances the game every tick and broadcasts the result."""

import threading
import time


class Clock:
    """Runs on its own thread. Each tick it calls GameState.advance() and
    sends the returned (connection, message) pairs: TICK to everyone online,
    PLOT_UPDATE for crops that became ready, DAY_END at the end of a day."""

    def __init__(self, game, tick_seconds):
        self._game = game
        self._tick_seconds = tick_seconds

    def start(self):
        """Start the clock thread. It is a daemon, so it ends with the server."""
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        next_at = time.monotonic()
        while True:
            # Sleep until the next tick. Scheduling from `next_at` instead of
            # "now" keeps the clock from drifting when a tick runs long.
            next_at += self._tick_seconds
            time.sleep(max(0, next_at - time.monotonic()))
            # Messages are sent after advance() has released the game lock,
            # so a slow client cannot stall the game.
            for conn, msg in self._game.advance():
                conn.send(msg)
