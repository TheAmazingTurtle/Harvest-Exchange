"""Harvest Exchange - pygame client.

The client never changes game state itself: it sends one request per player
action and draws whatever the server sends back. The network component
(network/client.py) reads the socket on a receiver thread and queues decoded
messages; the game component (game/ui/) drains that queue every frame, so the
window never blocks on recv().

Usage: python Genilo_K_MP_client.py [host] [port]
"""

import sys

from game.ui.app import App
from network.config import CLIENT_HOST, PORT


def main():
    """Read the optional host and port, then run the client window."""
    host = sys.argv[1] if len(sys.argv) > 1 else CLIENT_HOST
    port = int(sys.argv[2]) if len(sys.argv) > 2 else PORT
    App(host, port).run()


if __name__ == "__main__":
    main()
