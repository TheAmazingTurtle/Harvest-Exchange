"""Client window settings and colors.

No game numbers live here. Crop names, prices, seed costs, growth times and
demand all come from the server in WELCOME and DAY_END. The default server
address is in network/config.py.
"""

from pathlib import Path

# --- files ------------------------------------------------------------------
ASSETS = Path(__file__).resolve().parents[2] / "assets"   # sprites and font

# --- text -------------------------------------------------------------------
# m5x7 is a pixel font: it is only crisp at multiples of 16 px, and it is drawn
# without antialiasing so the pixels stay sharp.
FONT_FILE = ASSETS / "m5x7.ttf"
FONT_SIZES = {"normal": 32, "small": 32, "big": 48}

# --- window -----------------------------------------------------------------
W, H = 960, 640             # window size in pixels
FPS = 30                    # frames drawn per second
HISTORY_DAYS = 14           # daily prices kept for the graph
TOAST_SECONDS = 4           # how long a status message stays on screen
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]   # for day indexes

# --- colors (R, G, B) -------------------------------------------------------
BG = (32, 36, 30)           # window background
PANEL = (48, 54, 44)        # panels and text fields
PANEL_HI = (66, 74, 60)     # focused field, default button, graph lines
TEXT = (232, 230, 220)
MUTED = (160, 160, 150)     # labels and hints
SOIL = (110, 78, 50)
SOIL_WET = (84, 60, 40)     # a plot watered recently (still on cooldown)
SELECT = (255, 240, 140)    # selection outline and highlights
GOOD = (120, 200, 120)
BAD = (235, 110, 100)       # errors
WATER = (90, 160, 235)      # "can water now" dot
GOLD = (240, 210, 90)       # coin counter
GREEN_BTN = (70, 110, 70)   # plant / buy
BLUE_BTN = (60, 90, 130)    # water
BROWN_BTN = (130, 100, 50)  # harvest / sell
PURPLE_BTN = (110, 80, 130) # upgrade

# Line and label color per crop. A crop the server adds later without an
# entry here is drawn in FALLBACK_CROP_COLOR, so the client never breaks.
CROP_COLORS = {"grass": (150, 190, 90), "leek": (120, 200, 110), "onion": (215, 170, 110),
               "potato": (175, 120, 75), "strawberry": (230, 70, 75)}
FALLBACK_CROP_COLOR = (200, 200, 200)

# --- sprites ----------------------------------------------------------------
PLOT_SPRITE_SCALE = 4       # 16 px sprites drawn at 64 px on plots
ICON_SCALE = 2              # 32 px seed / crop icons in lists


def crop_color(crop):
    """The color used for a crop's name and graph line."""
    return CROP_COLORS.get(crop, FALLBACK_CROP_COLOR)
