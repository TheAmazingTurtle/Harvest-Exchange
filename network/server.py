"""A multi-client TCP server: one listening socket, one thread per client.

The server knows nothing about the application. For every accepted client it
asks `session_factory(connection)` for a session object, then feeds that
session the client's messages:

    session.handle(request)  -> list of reply messages (may raise Reject)
    session.close()          called once, when the client leaves

QUIT and ERROR are handled here (see network/protocol.py), so sessions only
deal with application messages.
"""

import socket
import threading

from .connection import Connection
from .log import log
from .protocol import QUIT, Reject, Request


class TcpServer:
    """Accepts clients and serves each one on its own thread."""

    def __init__(self, host, port, session_factory):
        self._address = (host, port)
        self._session_factory = session_factory

    def serve_forever(self):
        """Listen for clients until Ctrl+C."""
        # Open the listening TCP socket. SO_REUSEADDR lets the server restart
        # on the same port right away, without waiting out TIME_WAIT.
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(self._address)
        srv.listen()
        host, port = self._address
        log(f"listening on {host}:{port} (TCP)")
        try:
            # Accept clients forever; each one is served on its own thread.
            # Daemon threads end when the main thread exits.
            while True:
                sock, addr = srv.accept()
                conn = Connection(sock, addr)
                threading.Thread(target=self._serve, args=(conn,), daemon=True).start()
        except KeyboardInterrupt:
            log("shutting down")
        finally:
            srv.close()

    def _serve(self, conn):
        """Client thread: read and answer messages until the client leaves."""
        log(f"connect {conn.label}")
        session = self._session_factory(conn)
        try:
            # Handle messages in order until QUIT or the socket closes.
            for msg in conn.messages():
                if not self._dispatch(conn, session, msg):
                    break
        except (OSError, ValueError) as e:     # reset, bad JSON, line too long
            log(f"{conn.label} dropped: {e}")
        finally:
            # QUIT and a dropped connection are treated the same.
            session.close()
            conn.close()
            log(f"disconnect {conn.label}")

    @staticmethod
    def _dispatch(conn, session, msg):
        """Handle one message and send the replies. Returns False on QUIT."""
        try:
            req = Request(msg)
            if req.kind == QUIT:
                return False
            replies = session.handle(req)
        except Reject as e:
            # A refused request gets an ERROR; the connection stays open.
            replies = [e.to_msg()]
        for reply in replies:
            conn.send(reply)
        return True
