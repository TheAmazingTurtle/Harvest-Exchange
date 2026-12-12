"""Drawing helpers for the window."""

import pygame

from .button import Button
from .settings import BG, FONT_FILE, FONT_SIZES, MUTED, PANEL_HI, TEXT


class Painter:
    """Owns the window surface and fonts. Screens draw only through it."""

    def __init__(self, surface):
        self._surface = surface
        # The m5x7 pixel font in each named size, chosen by name in text().
        self._fonts = {name: pygame.font.Font(FONT_FILE, px) for name, px in FONT_SIZES.items()}
        # The font leaves empty space above the letters. Measure, once per size,
        # where capital letters start and how tall they are, so text is placed
        # by its visible letters (descenders hang below the returned box).
        self._caps = {}
        for name, font in self._fonts.items():
            box = font.render("H", False, TEXT).get_bounding_rect()
            self._caps[name] = (box.y, box.height)

    def fill(self, color):
        """Clear the whole window."""
        self._surface.fill(color)

    def text(self, s, pos, color=TEXT, size="normal", center=False, anchor="topleft"):
        """Draw `s` with its top-left (or center) at `pos`. Returns its box.

        The box spans the capital letters: from their top to the baseline.
        `anchor` picks another point of the box to place at `pos`, e.g.
        "bottomright" or "midleft"."""
        img = self._fonts[size].render(str(s), False, color)   # no antialiasing: crisp pixels
        cap_top, cap_height = self._caps[size]
        box = pygame.Rect(0, 0, img.get_width(), cap_height)
        setattr(box, "center" if center else anchor, pos)
        self._surface.blit(img, (box.x, box.y - cap_top))
        return box

    def text_width(self, s, size="normal"):
        """How wide `s` is when drawn, in pixels."""
        return self._fonts[size].size(str(s))[0]

    def image(self, surface, pos, center=False):
        """Draw a sprite with its top-left (or center) at `pos`. Returns its rect."""
        r = surface.get_rect(center=pos) if center else surface.get_rect(topleft=pos)
        self._surface.blit(surface, r)
        return r

    def rect(self, color, rect, width=0, radius=0):
        """A filled rectangle, or an outline when width > 0."""
        pygame.draw.rect(self._surface, color, rect, width, border_radius=radius)

    def circle(self, color, center, radius):
        pygame.draw.circle(self._surface, color, center, radius)

    def line(self, color, start, end):
        pygame.draw.line(self._surface, color, start, end)

    def polyline(self, color, points, width=1):
        """An open line through `points`."""
        pygame.draw.lines(self._surface, color, False, points, width)

    def button(self, rect, label, action, enabled=True, color=PANEL_HI):
        """Draw a button and return it, so the screen can route clicks to it."""
        b = Button(rect, label, action, enabled, color)
        # Lighten the button under the mouse; draw disabled ones flat and grey.
        fill = color
        if b.hovered(pygame.mouse.get_pos()):
            fill = tuple(min(255, c + 25) for c in color)
        self.rect(fill if enabled else BG, b.rect, radius=6)
        self.text(label, b.rect.center, TEXT if enabled else MUTED, "small", center=True)
        return b
