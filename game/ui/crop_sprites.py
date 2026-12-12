"""Slice crop sprite sheets into growth stages, seed packets and crop icons.

Each sheet is a grid of 16x16 cells. Each sprite row is one crop:
  columns 0-6  growth stages (seed in soil -> harvestable); empty cells are
               skipped, since some crops have only 6 stages
  column 7     seed packet icon
  column 8     harvested crop icon
  columns 9-13 star-quality variants and sign, not loaded

To add a crop that has its own row, add the row to CROP_SHEETS. To build a
crop from cells picked anywhere on a sheet, add it to PICKED_CROPS.
"""

import pygame

from .settings import ASSETS

CELL = 16                       # sprite size in the sheet, in pixels

# Crops with a full row: sheet file (in assets/) -> {sheet row: crop name}.
CROP_SHEETS = {
    "Spring_Crops.png": {1: "strawberry", 3: "leek", 5: "potato", 7: "onion"},
}

STAGE_COLS = range(0, 7)
SEED_COL = 7
CROP_COL = 8

# Crops built from individual cells, given as (column, row).
# Grass reuses leek art: leek's first growth sprite (seed in soil) as its seed
# icon, leek's 3rd-5th growth sprites as its stages, and the last of those as
# its harvested icon.
PICKED_CROPS = {
    "grass": {
        "sheet": "Spring_Crops.png",
        "stages": [(2, 3), (3, 3), (4, 3)],
        "seed": (0, 3),
        "crop": (4, 3),
    },
}


def load_crop_sprites(scale=1):
    """Return {crop: {"stages": [surface, ...], "seed": surface, "crop": surface}}.

    Sprites are enlarged `scale` times with nearest-neighbour scaling, so the
    pixel art stays sharp. Call after pygame.display.set_mode()."""
    crops = {}
    sheets = {}                         # file name -> loaded sheet, each loaded once

    # Crops with their own row: fixed columns for stages and icons.
    for filename, rows in CROP_SHEETS.items():
        sheet = _sheet(sheets, filename)
        for row, name in rows.items():
            # Growth stages in order, skipping empty cells (6- or 7-stage crops).
            stages = [cell for cell in (_cell(sheet, col, row, scale) for col in STAGE_COLS)
                      if cell is not None]
            # The stages plus the two inventory icons.
            crops[name] = {
                "stages": stages,
                "seed": _cell(sheet, SEED_COL, row, scale),
                "crop": _cell(sheet, CROP_COL, row, scale),
            }

    # Crops assembled from picked cells.
    for name, spec in PICKED_CROPS.items():
        sheet = _sheet(sheets, spec["sheet"])
        crops[name] = {
            "stages": [_cell(sheet, col, row, scale) for col, row in spec["stages"]],
            "seed": _cell(sheet, *spec["seed"], scale),
            "crop": _cell(sheet, *spec["crop"], scale),
        }
    return crops


def _sheet(cache, filename):
    """Load a sheet from assets/, or reuse it if it was already loaded.
    convert_alpha() keeps transparency and makes drawing faster."""
    if filename not in cache:
        cache[filename] = pygame.image.load(ASSETS / filename).convert_alpha()
    return cache[filename]


def _cell(sheet, col, row, scale):
    """Cut one cell out and scale it. Returns None for a fully transparent cell."""
    sprite = sheet.subsurface((col * CELL, row * CELL, CELL, CELL))
    if sprite.get_bounding_rect().width == 0:
        return None
    size = CELL * scale
    return pygame.transform.scale(sprite, (size, size))   # scale() = nearest neighbour
