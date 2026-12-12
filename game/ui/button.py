"""A clickable button."""

import pygame


class Button:
    """A rectangle that runs `action` when clicked, if it is enabled.
    Painter.button() draws it; the screen keeps it to route clicks."""

    def __init__(self, rect, label, action, enabled, color):
        self._rect = pygame.Rect(rect)
        self._label = label
        self._action = action           # function called on click
        self._enabled = enabled         # disabled buttons are drawn grey
        self._color = color

    @property
    def rect(self):
        """A copy of the button's rectangle."""
        return pygame.Rect(self._rect)

    @property
    def label(self):
        return self._label

    @property
    def enabled(self):
        return self._enabled

    @property
    def color(self):
        return self._color

    def hovered(self, pos):
        """True if `pos` is on the button and it is enabled."""
        return self._enabled and self._rect.collidepoint(pos)

    def click(self, pos):
        """Run the action if `pos` is on an enabled button. Returns True if it ran."""
        if self.hovered(pos):
            self._action()
            return True
        return False
