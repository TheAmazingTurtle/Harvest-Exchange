"""Short status messages that fade out after a few seconds."""

import time

from .settings import TEXT, TOAST_SECONDS


class Toasts:
    """A short list of messages that expire after TOAST_SECONDS."""

    def __init__(self, keep=4):
        self._items = []                # (text, color, expires_at)
        self._keep = keep               # oldest messages beyond this are dropped

    def add(self, text, color=TEXT):
        """Show a new message."""
        self._items = (self._items + [(text, color, time.time() + TOAST_SECONDS)])[-self._keep:]

    def draw(self, painter, x, y, count=3):
        """Draw the newest `count` messages that have not expired yet."""
        # Drop expired messages first.
        now = time.time()
        self._items = [t for t in self._items if t[2] > now]
        # One line per message, oldest on top.
        for i, (text, color, _) in enumerate(self._items[-count:]):
            painter.text(text, (x, y + i * 22), color, "small")
