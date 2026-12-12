"""One player's session: turns protocol requests into game actions."""

from network.log import log
from network.protocol import Reject

from ..config import CROPS, KEEP_SECONDS, MAX_NAME, MAX_QTY


class PlayerSession:
    """The game's side of one client connection, created by network.server.
    TcpServer for every client it accepts. It allows only JOIN until the
    client has a farm, then game requests, until the client leaves."""

    def __init__(self, game, conn):
        self._game = game                       # the shared GameState
        self._conn = conn                       # used to reach this player from the clock
        self._farm = None                       # set by a successful JOIN
        # Message type -> method that handles it (after JOIN).
        self._actions = {"PLANT": self._plant, "WATER": self._water, "HARVEST": self._harvest,
                         "BUY": self._buy, "SELL": self._sell}

    def handle(self, req):
        """Handle one request and return the replies. Raises Reject."""
        if self._farm is None:
            # Not joined yet: only JOIN is allowed.
            return self._join(req)
        # Joined: look up the handler for this message type.
        action = self._actions.get(req.kind)
        if action is None:
            raise Reject(f"unknown message {req.kind!r}")
        return action(req)

    def close(self):
        """The client left (QUIT or a dropped connection, treated the same):
        the farm goes offline and its keep timer starts."""
        if self._farm is not None:
            self._game.leave(self._farm)
            log(f"{self._farm.name} [{self._farm.code}] left; farm kept for {KEEP_SECONDS}s")

    # ------------------------------------------------------------ actions --
    # Each method reads and checks the message fields, then asks GameState
    # to do the action. Both may raise Reject.

    def _join(self, req):
        """JOIN: create a farm, or reconnect to one with its code."""
        if req.kind != "JOIN":
            raise Reject("send JOIN first")
        name = req.text("name")[:MAX_NAME] or "Farmer"
        code = req.text("code").upper()
        self._farm, welcome = self._game.join(self._conn, name, code)
        log(f"{self._conn.label} joined as {self._farm.name} [{self._farm.code}]")
        return [welcome]

    def _plant(self, req):
        """PLANT x, y, seed."""
        return self._game.plant(self._farm, req.integer("x"), req.integer("y"), _crop(req, "seed"))

    def _water(self, req):
        """WATER x, y."""
        return self._game.water(self._farm, req.integer("x"), req.integer("y"))

    def _harvest(self, req):
        """HARVEST x, y."""
        return self._game.harvest(self._farm, req.integer("x"), req.integer("y"))

    def _buy(self, req):
        """BUY item, qty: item is a crop name (seeds) or "upgrade"."""
        if req.get("item") == "upgrade":
            return self._game.upgrade(self._farm)
        return self._game.buy_seeds(self._farm, _crop(req, "item"),
                                    req.integer("qty", 1, MAX_QTY))

    def _sell(self, req):
        """SELL crop, qty."""
        return self._game.sell(self._farm, _crop(req, "crop"), req.integer("qty", 1, MAX_QTY))


def _crop(req, key):
    """A request field that must name a known crop."""
    return req.choice(key, CROPS, "crop")
