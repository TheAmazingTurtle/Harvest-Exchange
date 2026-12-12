"""The client application: window, main loop, and screen switching."""

import pygame

from network.client import Network
from network.config import CLIENT_HOST, PORT

from .crop_sprites import load_crop_sprites
from .farm_screen import FarmScreen
from .game_model import GameModel
from .join_screen import JoinScreen
from .market_screen import MarketScreen
from .painter import Painter
from .settings import BAD, BG, FPS, H, ICON_SCALE, PLOT_SPRITE_SCALE, SELECT, W
from .toasts import Toasts


class App:
    """Runs the pygame loop. The client never changes game state itself: it
    sends one request per player action and draws what the server sends back."""

    def __init__(self, host, port):
        # Window and frame clock.
        pygame.init()
        pygame.display.set_caption("Harvest Exchange")
        self._painter = Painter(pygame.display.set_mode((W, H)))
        self._clock = pygame.time.Clock()
        # Sprites in two sizes. Loading needs the window to exist first.
        self._plot_sprites = load_crop_sprites(PLOT_SPRITE_SCALE)
        self._icons = load_crop_sprites(ICON_SCALE)
        # Connection, game data and status messages.
        self._net = Network()
        self._model = GameModel()
        self._toasts = Toasts()
        # The three screens; the app starts on the join screen.
        self._join_screen = JoinScreen(self, f"{host}:{port}")
        self._farm_screen = FarmScreen(self)
        self._screens = {"join": self._join_screen, "farm": self._farm_screen,
                         "market": MarketScreen(self)}
        self._screen = self._join_screen

    # ------------------------------------------------ used by the screens --

    @property
    def model(self):
        return self._model

    @property
    def toasts(self):
        return self._toasts

    def plot_sprites(self, crop):
        """Large sprites for a crop ({"stages", "seed", "crop"}), or None if it has no art."""
        return self._plot_sprites.get(crop)

    def icons(self, crop):
        """Small sprites for a crop, for lists and the market, or None."""
        return self._icons.get(crop)

    def send(self, msg_type, **fields):
        """Send one request to the server."""
        self._net.send(msg_type, **fields)

    def show(self, name):
        """Switch to the "join", "farm" or "market" screen."""
        self._screen = self._screens[name]
        self._screen.on_show()

    def join(self, server, name, code):
        """Connect and send JOIN. Returns an error text, or None on success
        (the WELCOME reply then switches to the farm screen)."""
        # "host:port"; either part may be left out.
        host, _, port = server.partition(":")
        try:
            self._net.connect(host or CLIENT_HOST, int(port or PORT))
        except (OSError, ValueError) as e:
            return f"Cannot connect: {e}"
        self._net.send("JOIN", name=name or "Farmer", code=code.strip().upper() or None)
        return None

    # -------------------------------------------------------------- loop --

    def run(self):
        """The main loop: messages, input, drawing, FPS times per second."""
        running = True
        while running:
            # 1. Apply everything the server sent since the last frame.
            for msg in self._net.poll():
                self._handle(msg)
            # 2. Pass keyboard and mouse input to the current screen.
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN:
                    self._screen.on_key(e)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self._screen.on_click(e.pos)
            # 3. Draw the current screen.
            self._painter.fill(BG)
            self._screen.render(self._painter)
            pygame.display.flip()
            self._clock.tick(FPS)
        # Window closed: say QUIT so the server starts the farm's keep timer.
        self._net.close()
        pygame.quit()

    def _handle(self, msg):
        """Update the model from a server message, then react in the UI."""
        self._model.apply(msg)
        t = msg.get("type")
        joining = self._screen is self._join_screen
        if t == "WELCOME":
            # Joined: go to the farm and show the code needed to reconnect.
            self._farm_screen.reset()
            self.show("farm")
            self._toasts.add(f"Farm code {self._model.code} - keep it to reconnect", SELECT)
        elif t == "DAY_END":
            self._toasts.add(f"Day {self._model.day} ({self._model.weekday}) - "
                             "market prices updated", SELECT)
        elif t == "ERROR":
            # A refused JOIN is shown on the form and the connection closed;
            # any other refusal is a toast.
            if joining:
                self._join_screen.show_error(msg["reason"])
                self._net.close(quit_msg=False)
            else:
                self._toasts.add(msg["reason"], BAD)
        elif t == Network.DISCONNECTED and not joining:
            # Lost the server mid-game: back to the form, ready to reconnect.
            self._join_screen.show_error("Disconnected from server")
            self._join_screen.prefill_code(self._model.code)
            self.show("join")
