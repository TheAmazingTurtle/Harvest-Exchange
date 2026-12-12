"""Base class for the screens shown while playing."""

from .clipboard import copy_text
from .screen import Screen
from .settings import BAD, BG, GOLD, MUTED, PANEL, PANEL_HI, SELECT, W

TOPBAR_HEIGHT = 50
DAY_X = 260                 # left edge of the day section, after the code and Copy button


class GameScreen(Screen):
    """A screen with the top bar: player, day, market clock and coins."""

    def _draw_topbar(self, p):
        """Draw the bar across the top of the window."""
        m = self._app.model
        p.rect(PANEL, (0, 0, W, TOPBAR_HEIGHT))
        # Player name and farm code, on two lines, with a button to copy the code.
        p.text(m.name, (14, 8), SELECT)
        code_box = p.text(f"code {m.code}", (14, 30), MUTED, "small")
        self._button(p, (code_box.right + 8, 26, 56, 20), "Copy", self._copy_code,
                     color=PANEL_HI)
        # Day, and a bar showing how much of the day has passed.
        p.text(f"Day {m.day} - {m.weekday}", (DAY_X, 8))
        frac = m.day_tick / m.day_ticks
        p.rect(BG, (DAY_X, 32, 150, 8), radius=4)
        p.rect(SELECT, (DAY_X, 32, int(150 * frac), 8), radius=4)
        p.text(f"{m.day_ticks - m.day_tick}s left", (DAY_X + 160, 30), MUTED, "small")
        # Coins and number of players online, right-aligned.
        p.text(f"{m.coins} coins", (W - 150, 18), GOLD, anchor="topright")
        p.text(f"{m.players_online} online", (W - 14, 18), MUTED, anchor="topright")

    def _copy_code(self):
        """Put the farm code on the system clipboard, so it can be pasted into
        the Reconnect form later or sent to another device."""
        if copy_text(self._app.model.code):
            self._app.toasts.add(f"Farm code {self._app.model.code} copied", SELECT)
        else:
            self._app.toasts.add("Could not reach the clipboard", BAD)
