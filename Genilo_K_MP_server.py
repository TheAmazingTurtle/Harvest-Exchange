"""Harvest Exchange - authoritative game server.

Wires the two components together:

    network/   TcpServer: listening socket, one thread per client, framing
    game/      GameState (all shared data, behind one lock), a PlayerSession
               per client, and the Clock thread that broadcasts every tick

Wire format: one JSON object per line ("\\n"-terminated), each with a "type".

Usage: python Genilo_K_MP_server.py [--host 0.0.0.0] [--port 5050] [--tick 1.0]
"""

import argparse

from game.config import TICK_SECONDS
from game.logic.clock import Clock
from game.logic.game_state import GameState
from game.logic.session import PlayerSession
from network.config import PORT, SERVER_HOST
from network.log import log
from network.server import TcpServer


def main():
    """Read the command line and run the server."""
    # Command-line options; defaults come from network/config.py and game/config.py.
    ap = argparse.ArgumentParser(description="Harvest Exchange server")
    ap.add_argument("--host", default=SERVER_HOST)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--tick", type=float, default=TICK_SECONDS,
                    help="seconds per tick (lower it to speed up testing)")
    args = ap.parse_args()

    game = GameState()
    log(f"Harvest Exchange: {args.tick}s per tick")
    Clock(game, args.tick).start()
    # Blocks until Ctrl+C. Every accepted client gets its own PlayerSession.
    TcpServer(args.host, args.port, lambda conn: PlayerSession(game, conn)).serve_forever()


if __name__ == "__main__":
    main()
