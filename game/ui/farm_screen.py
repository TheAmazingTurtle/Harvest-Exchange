"""The farm screen: the plot grid and the player's inventory."""

import pygame

from .game_screen import GameScreen
from .seed_carousel import SeedCarousel
from .settings import (BAD, BLUE_BTN, BROWN_BTN, GREEN_BTN, MUTED, PANEL, SELECT, SOIL,
                       SOIL_WET, TEXT, WATER, crop_color)

# W A S D -> (dx, dy) for moving the plot selection.
MOVES = {pygame.K_w: (0, -1), pygame.K_s: (0, 1), pygame.K_a: (-1, 0), pygame.K_d: (1, 0)}

# Left side: the plot grid is centered in GRID_AREA, with a line about the
# selected plot above it, the action buttons below it, and toasts at the bottom.
GRID_AREA = pygame.Rect(40, 82, 520, 450)
BUTTON_Y = 546
TOAST_Y = 596

# Right-hand column: the seed carousel on top, the inventory panel below it.
CAROUSEL_AREA = (600, 70, 340, 116)
PANEL_AREA = (600, 194, 340, 350)

# Inventory table: x of the name column, and the right edges of the number columns.
TABLE_NAME_X = 16
TABLE_COLUMNS = (("Seeds", 196), ("Stock", 258), ("Price", 324))

# Help lines at the bottom of the inventory panel.
LEGEND = ["WASD / click: select plot", "Q / E: change seed", "Blue dot: can water",
          "Dark soil: just watered", "Number: ticks left"]


class FarmScreen(GameScreen):
    """Shows the plots and the inventory. The player selects a plot and a
    seed, then plants, waters or harvests; each action is one request."""

    def __init__(self, app):
        super().__init__(app)
        self._carousel = SeedCarousel(CAROUSEL_AREA)    # chooses the seed in hand
        self.reset()

    def reset(self):
        """Select the top-left plot and the first seed (after a new WELCOME)."""
        self._sel = (0, 0)
        self._carousel.reset()

    # ------------------------------------------------------------ actions --

    def _plant(self):
        """Ask the server to plant the seed in hand on the selected plot."""
        seed = self._carousel.current(self._app.model)
        if seed is None:
            self._app.toasts.add("No seeds - buy some at the market (M)", BAD)
        else:
            self._app.send("PLANT", x=self._sel[0], y=self._sel[1], seed=seed)

    def _water(self):
        """Ask the server to water the selected plot."""
        self._app.send("WATER", x=self._sel[0], y=self._sel[1])

    def _harvest(self):
        """Ask the server to harvest the selected plot."""
        self._app.send("HARVEST", x=self._sel[0], y=self._sel[1])

    # -------------------------------------------------------------- input --

    def on_key(self, e):
        """Keyboard: M market, WASD move, Q/E change seed, P/R/H act."""
        if e.key == pygame.K_m:
            self._app.show("market")
        elif e.key in MOVES:
            # Move the selection, wrapping around the grid edges.
            dx, dy = MOVES[e.key]
            grid = self._app.model.grid
            self._sel = ((self._sel[0] + dx) % grid, (self._sel[1] + dy) % grid)
        elif e.key == pygame.K_q:
            self._carousel.step(self._app.model, -1)
        elif e.key == pygame.K_e:
            self._carousel.step(self._app.model, +1)
        elif e.key == pygame.K_p:
            self._plant()
        elif e.key == pygame.K_r:
            self._water()
        elif e.key == pygame.K_h:
            self._harvest()

    def on_click(self, pos):
        """A click on a plot selects it; a click on a carousel side slot
        rotates the seed in hand; a click on a button presses it."""
        if self._carousel.on_click(self._app.model, pos):
            return True
        ox, oy, cell = self._grid_geometry()
        gx, gy = (pos[0] - ox) // cell, (pos[1] - oy) // cell
        grid = self._app.model.grid
        if 0 <= gx < grid and 0 <= gy < grid:
            self._sel = (gx, gy)
        return super().on_click(pos)

    # ------------------------------------------------------------ drawing --

    def _grid_geometry(self):
        """Top-left corner and cell size of the plot grid, centered in GRID_AREA."""
        grid = self._app.model.grid
        cell = min(96, GRID_AREA.h // grid)
        size = cell * grid
        return (GRID_AREA.x + (GRID_AREA.w - size) // 2,
                GRID_AREA.y + (GRID_AREA.h - size) // 2, cell)

    def draw(self, p):
        """Draw the whole farm screen."""
        m = self._app.model
        self._draw_topbar(p)

        # The plot grid, with an outline around the selected plot, and a line
        # describing the selected plot above it (plots are too small for names).
        ox, oy, cell = self._grid_geometry()
        for y in range(m.grid):
            for x in range(m.grid):
                r = pygame.Rect(ox + x * cell + 3, oy + y * cell + 3, cell - 6, cell - 6)
                self._draw_plot(p, r, m.plot(x, y))
                if (x, y) == self._sel:
                    p.rect(SELECT, r.inflate(4, 4), 3, radius=8)
        p.text(self._selected_text(), (GRID_AREA.centerx, oy - 8), TEXT, anchor="midbottom")

        # Right-hand column: seed in hand, then the inventory panel.
        self._carousel.draw(p, m, self._app.icons, self._app.plot_sprites)
        self._draw_side_panel(p, pygame.Rect(PANEL_AREA))

        # Action buttons, then status messages along the bottom.
        self._button(p, (40, BUTTON_Y, 125, 38), "Plant [P]", self._plant, color=GREEN_BTN)
        self._button(p, (172, BUTTON_Y, 125, 38), "Water [R]", self._water, color=BLUE_BTN)
        self._button(p, (304, BUTTON_Y, 125, 38), "Harvest [H]", self._harvest, color=BROWN_BTN)
        self._button(p, (436, BUTTON_Y, 125, 38), "Market [M]", lambda: self._app.show("market"))
        self._app.toasts.draw(p, 40, TOAST_Y, count=2)

    def _selected_text(self):
        """One line about the selected plot, e.g. "potato - 36 ticks left"."""
        plot = self._app.model.plot(*self._sel)
        if not plot or plot["state"] == "empty":
            return "empty plot"
        if plot["state"] == "ready":
            return f"{plot['crop']} - ready to harvest"
        return f"{plot['crop']} - {self._app.model.ticks_left(plot)} ticks left"

    def _draw_plot(self, p, rect, plot):
        """Draw one plot: soil, crop sprite, countdown and water dot."""
        m = self._app.model
        state = plot["state"] if plot else "empty"

        # Empty plot: bare soil.
        if state == "empty":
            p.rect(SOIL, rect, radius=6)
            return

        # Soil is darker while the plot's watering cooldown runs.
        crop = plot["crop"]
        ready = state == "ready"
        p.rect(SOIL_WET if not ready and m.recently_watered(plot) else SOIL, rect, radius=6)

        # The crop: its growth-stage sprite, or a growing circle if it has no art.
        sprites = self._app.plot_sprites(crop)
        frac = 1.0 if ready else m.growth_fraction(plot)
        if sprites and sprites["stages"]:
            p.image(self._stage_sprite(sprites["stages"], frac, ready),
                    (rect.centerx, rect.centery - 6), center=True)
        else:
            p.circle(crop_color(crop), rect.center, int(rect.w * 0.32 * max(0.05, frac)) + 3)

        # Bottom line: READY, or ticks left and the water dot.
        if ready:
            p.text("READY", (rect.centerx, rect.bottom - 6), SELECT, "small", anchor="midbottom")
            return
        p.text(f"{m.ticks_left(plot)}t", (rect.x + 6, rect.bottom - 6), TEXT, "small",
               anchor="bottomleft")
        if m.can_water(plot):
            p.circle(WATER, (rect.right - 12, rect.bottom - 12), 6)

    @staticmethod
    def _stage_sprite(stages, frac, ready):
        """The last stage means harvestable, so a growing crop moves evenly
        through the other stages and the last one appears only when ready."""
        if ready or len(stages) == 1:
            return stages[-1]
        return stages[min(len(stages) - 2, int(frac * (len(stages) - 1)))]

    def _draw_side_panel(self, p, area):
        """The inventory panel: a table of seeds, stock and prices, then help."""
        m = self._app.model
        px, top = area.x, area.y
        p.rect(PANEL, area, radius=8)

        # Table header: crop name, then right-aligned number columns.
        p.text("Crop", (px + TABLE_NAME_X, top + 12), MUTED)
        for title, right in TABLE_COLUMNS:
            p.text(title, (px + right, top + 12), MUTED, anchor="topright")

        # One row per crop: seeds owned, harvested stock, today's price.
        for i, c in enumerate(m.crop_names):
            y = top + 38 + i * 24
            price = m.price(c)
            values = (m.seeds(c), m.stored(c), "?" if price is None else f"{price}c")
            p.text(c, (px + TABLE_NAME_X, y), crop_color(c))
            for (_, right), value in zip(TABLE_COLUMNS, values):
                p.text(value, (px + right, y), TEXT, anchor="topright")

        # Controls and plot markers.
        legend_top = top + 48 + len(m.crop_names) * 24
        for i, line in enumerate(LEGEND):
            p.text(line, (px + TABLE_NAME_X, legend_top + i * 24), MUTED, "small")
