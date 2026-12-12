"""The seed-in-hand carousel: <- Q  [prev] [CURRENT] [next]  E ->"""

import pygame

from .settings import BAD, MUTED, PANEL, PANEL_HI, SELECT, crop_color

# Slot sizes in pixels. The middle slot is the seed in hand and is larger.
SIDE_SLOT = 52
MIDDLE_SLOT = 72
SLOT_GAP = 16                   # space between the middle slot and each side slot
TOP_MARGIN = 10                 # space above the slots inside the box


class SeedCarousel:
    """Chooses the seed in hand among the seeds the player owns.

    Three slots are always drawn: the previous seed, the seed in hand, and
    the next seed. Q / E (or clicking a side slot) rotate through the owned
    seeds, wrapping around. Slots with nothing to show are drawn empty.

    The selection is remembered by crop name, so buying or planting other
    seeds never changes it. When the selected seed runs out, the next owned
    seed in crop order takes its place."""

    def __init__(self, area):
        self._area = pygame.Rect(area)  # the carousel's box on screen
        self._selected = None           # crop name the player picked, or None

        # Slot rectangles, centered horizontally in the box.
        cx, cy = self._area.centerx, self._area.y + TOP_MARGIN + MIDDLE_SLOT // 2
        self._middle = pygame.Rect(0, 0, MIDDLE_SLOT, MIDDLE_SLOT)
        self._middle.center = (cx, cy)
        offset = MIDDLE_SLOT // 2 + SLOT_GAP + SIDE_SLOT // 2
        self._prev = pygame.Rect(0, 0, SIDE_SLOT, SIDE_SLOT)
        self._prev.center = (cx - offset, cy)
        self._next = pygame.Rect(0, 0, SIDE_SLOT, SIDE_SLOT)
        self._next.center = (cx + offset, cy)

    def reset(self):
        """Forget the selection (after a new WELCOME)."""
        self._selected = None

    # -------------------------------------------------------- selection --

    def current(self, model):
        """The seed in hand, or None when the player owns no seeds."""
        owned = model.owned_seeds()
        if not owned:
            return None
        if self._selected in owned:
            return self._selected
        # Nothing picked yet, or the picked seed ran out: take the next owned
        # seed after it in crop order (the first owned seed if nothing was picked).
        names = model.crop_names
        start = names.index(self._selected) if self._selected in names else -1
        for i in range(1, len(names) + 1):
            crop = names[(start + i) % len(names)]
            if crop in owned:
                return crop
        return None

    def step(self, model, delta):
        """Rotate by `delta` (-1 = previous / Q, +1 = next / E)."""
        owned = model.owned_seeds()
        cur = self.current(model)
        if cur is not None:
            self._selected = owned[(owned.index(cur) + delta) % len(owned)]

    def _neighbours(self, model):
        """(previous, current, next) seeds. The side slots stay empty unless
        there is a different seed to rotate to."""
        owned = model.owned_seeds()
        cur = self.current(model)
        if cur is None or len(owned) < 2:
            return None, cur, None
        i = owned.index(cur)
        return owned[(i - 1) % len(owned)], cur, owned[(i + 1) % len(owned)]

    # ------------------------------------------------------------ input --

    def on_click(self, model, pos):
        """A click on a side slot rotates to it. Returns True if handled."""
        if self._prev.collidepoint(pos):
            self.step(model, -1)
            return True
        if self._next.collidepoint(pos):
            self.step(model, +1)
            return True
        return False

    # ---------------------------------------------------------- drawing --

    def draw(self, p, model, small_sprites, large_sprites):
        """Draw the carousel. `small_sprites(crop)` / `large_sprites(crop)`
        return a crop's 2x / 4x sprites, or None if it has no art."""
        prev, cur, nxt = self._neighbours(model)
        p.rect(PANEL, self._area, radius=8)

        # Key hints at the two ends.
        cy = self._middle.centery
        p.text("<- Q", (self._area.x + 12, cy), MUTED, anchor="midleft")
        p.text("E ->", (self._area.right - 12, cy), MUTED, anchor="midright")

        # Side slots (2x icons), then the larger middle slot (4x icon).
        self._draw_slot(p, self._prev, prev, small_sprites, False)
        self._draw_slot(p, self._next, nxt, small_sprites, False)
        self._draw_slot(p, self._middle, cur, large_sprites, True)

        # Name and count of the seed in hand under the middle slot.
        label_pos = (self._middle.centerx, self._middle.bottom + 8)
        if cur is None:
            p.text("no seeds - buy at market", label_pos, BAD, "small", anchor="midtop")
        else:
            p.text(f"{cur}  x{model.seeds(cur)}", label_pos, crop_color(cur), "small",
                   anchor="midtop")

    @staticmethod
    def _draw_slot(p, rect, crop, sprites, selected):
        """One slot: a box with the seed's icon, or nothing when empty."""
        # The middle slot is lighter with a highlighted outline.
        p.rect(PANEL_HI if selected else (40, 45, 37), rect, radius=6)
        p.rect(SELECT if selected else MUTED, rect, 2, radius=6)
        if crop is None:
            return                      # an empty slot
        art = sprites(crop)
        if art and art["seed"]:
            p.image(art["seed"], rect.center, center=True)
        else:                           # no art: a colored square instead
            p.rect(crop_color(crop), rect.inflate(-rect.w // 2, -rect.h // 2), radius=4)
