"""The market screen: buy, sell, upgrade, price graph and leaderboard."""

import pygame

from .game_screen import GameScreen
from .settings import (BROWN_BTN, GREEN_BTN, H, MUTED, PANEL, PANEL_HI, PURPLE_BTN,
                       SELECT, TEXT, W, WEEKDAYS, crop_color)

# Left panel: the crop table. Right column: price graph and leaderboard.
TABLE_AREA = pygame.Rect(20, 62, 600, 476)
GRAPH_AREA = pygame.Rect(632, 62, 308, 250)
LEADERBOARD_AREA = pygame.Rect(632, 320, 308, 218)

# Crop table: icon and name x, then the right edges of the number columns.
ICON_X = 30
NAME_X = 72
COLUMNS = (("Sell", 330), ("Seed", 400), ("Seeds", 480), ("Stock", 560))
ROW_TOP, ROW_HEIGHT = 98, 76            # crop rows: first row's y, distance between rows


def demand_summary(mults):
    """Describe a crop's weekly demand, e.g. "x1.5 Mon, Tue; x0.75 other days".

    `mults` is the list of 7 weekday multipliers (Mon..Sun) from the server."""
    # Group the weekdays by multiplier, keeping weekday order inside a group.
    groups = {}
    for day, mult in enumerate(mults):
        groups.setdefault(mult, []).append(WEEKDAYS[day])
    if len(groups) == 1:
        return f"x{mults[0]:g} every day"
    # The largest group is "other days"; list the rest by name, highest first.
    common = max(groups, key=lambda mult: len(groups[mult]))
    named = [f"x{mult:g} {', '.join(days)}" for mult, days in
             sorted(groups.items(), key=lambda g: -g[0]) if mult != common]
    return "; ".join(named + [f"x{common:g} other days"])


class MarketScreen(GameScreen):
    """Buy seeds, sell crops, upgrade the farm, and watch prices."""

    def on_key(self, e):
        """M or Esc goes back to the farm."""
        if e.key in (pygame.K_m, pygame.K_ESCAPE):
            self._app.show("farm")

    def draw(self, p):
        """Draw the whole market screen."""
        self._draw_topbar(p)

        # Left panel: header row, one row per crop, then the upgrade button.
        p.rect(PANEL, TABLE_AREA, radius=8)
        p.text("Crop", (NAME_X, TABLE_AREA.y + 10), MUTED)
        for title, right in COLUMNS:
            p.text(title, (right, TABLE_AREA.y + 10), MUTED, anchor="topright")
        for i, c in enumerate(self._app.model.crop_names):
            self._draw_crop_row(p, c, ROW_TOP + i * ROW_HEIGHT)
        self._draw_upgrade(p)

        # Right column: price graph and leaderboard.
        self._draw_graph(p, GRAPH_AREA)
        self._draw_leaderboard(p, LEADERBOARD_AREA)

        # Status messages under the table, and the back button.
        self._app.toasts.draw(p, TABLE_AREA.x + 16, TABLE_AREA.bottom + 14)
        self._button(p, (W - 220, H - 50, 206, 36), "Back to farm [Esc]",
                     lambda: self._app.show("farm"))

    def _draw_crop_row(self, p, crop, y):
        """One crop: icon, prices, counts, weekly demand, buy/sell buttons."""
        m, send = self._app.model, self._app.send

        # Icon, name, then the number columns.
        icons = self._app.icons(crop)
        if icons and icons["crop"]:
            p.image(icons["crop"], (ICON_X, y - 9))
        p.text(crop, (NAME_X, y), crop_color(crop))
        values = (f"{m.price(crop)}c", f"{m.seed_price(crop)}c", m.seeds(crop), m.stored(crop))
        for (title, right), value in zip(COLUMNS, values):
            p.text(value, (right, y), MUTED if title == "Seed" else TEXT, anchor="topright")

        # Weekly demand pattern from the server's multipliers; a fixed-price
        # crop (grass) has none.
        if m.is_fixed_price(crop):
            line = "fixed price - free seeds, always sells"
        else:
            line = f"demand {demand_summary(m.demand_mult(crop))}"
        p.text(line, (NAME_X, y + 22), MUTED, "small")

        # Buy and sell buttons; each is disabled when the action can't succeed.
        cost, stored, by = m.seed_price(crop), m.stored(crop), y + 40
        self._button(p, (NAME_X, by, 80, 28), "Buy 1", lambda: send("BUY", item=crop, qty=1),
                     m.coins >= cost, GREEN_BTN)
        self._button(p, (NAME_X + 88, by, 80, 28), "Buy 5", lambda: send("BUY", item=crop, qty=5),
                     m.coins >= cost * 5, GREEN_BTN)
        self._button(p, (NAME_X + 200, by, 80, 28), "Sell 1",
                     lambda: send("SELL", crop=crop, qty=1), stored >= 1, BROWN_BTN)
        self._button(p, (NAME_X + 288, by, 100, 28), "Sell all",
                     lambda: send("SELL", crop=crop, qty=stored), stored >= 1, BROWN_BTN)

    def _draw_upgrade(self, p):
        """The upgrade button, or a note when the farm is at full size."""
        m = self._app.model
        y = TABLE_AREA.bottom - 46
        cost = m.next_upgrade_cost()
        if cost is None:
            p.text(f"Farm fully upgraded ({m.grid}x{m.grid})", (NAME_X, y + 10), MUTED)
            return
        size = m.grid + 1
        self._button(p, (NAME_X, y, 340, 34), f"Upgrade farm to {size}x{size} ({cost}c)",
                     lambda: self._app.send("BUY", item="upgrade", qty=1),
                     m.coins >= cost, PURPLE_BTN)

    def _draw_graph(self, p, area):
        """Line graph of each market crop's daily price over the recent days."""
        p.rect(PANEL, area, radius=8)
        p.text("Price, past days", (area.x + 14, area.y + 12), MUTED)
        plot = pygame.Rect(area.x + 44, area.y + 40, area.w - 58, area.h - 104)
        # Fixed-price crops would only draw a flat line, so they are left out.
        m = self._app.model
        history = {c: v for c, v in m.history().items()
                   if c in m.crop_names and not m.is_fixed_price(c)}
        series = [v for v in history.values() if v]
        if not series:
            return

        # Y axis from 0 to a little above the highest price, with 3 grid lines.
        top = max(10, int(max(max(v) for v in series) * 1.1))
        for frac in (0, 0.5, 1):
            y = plot.bottom - frac * plot.h
            p.line(PANEL_HI, (plot.x, y), (plot.right, y))
            p.text(int(top * frac), (plot.x - 6, y), MUTED, "small", anchor="midright")

        # One line per crop; a dot marks today's price.
        step = plot.w / max(1, max(len(v) for v in series) - 1)
        for c, vals in history.items():
            if not vals:
                continue
            pts = [(plot.x + i * step, plot.bottom - v / top * plot.h) for i, v in enumerate(vals)]
            if len(pts) > 1:
                p.polyline(crop_color(c), pts, 2)
            p.circle(crop_color(c), pts[-1], 3)

        # Legend under the graph, two entries per line.
        for i, c in enumerate(history):
            x = area.x + 14 + (i % 2) * 146
            y = area.bottom - 50 + (i // 2) * 24
            p.rect(crop_color(c), (x, y + 2, 10, 10))
            p.text(c, (x + 16, y), TEXT, "small")

    def _draw_leaderboard(self, p, area):
        """Top farms by net worth. You are highlighted; offline players are grey."""
        p.rect(PANEL, area, radius=8)
        p.text("Leaderboard (net worth)", (area.x + 14, area.y + 12), MUTED)
        me = self._app.model.name
        for i, row in enumerate(self._app.model.leaderboard[:7]):
            y = area.y + 40 + i * 24
            color = SELECT if row["name"] == me else (TEXT if row["online"] else MUTED)
            p.text(f"{i + 1}. {row['name']}", (area.x + 14, y), color, "small")
            p.text(row["worth"], (area.right - 14, y), color, "small", anchor="topright")
