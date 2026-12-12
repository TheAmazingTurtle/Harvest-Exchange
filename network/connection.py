"""The server side of one TCP connection."""

import socket
import threading

from .framing import LineDecoder, encode

from .config import MAX_LINE, RECV_SIZE


class Connection:
    """A client socket with its own send lock. Several threads may send on
    it (the client's own thread and any thread that broadcasts, such as a
    game clock), and the lock stops their bytes from interleaving."""

    def __init__(self, sock, addr):
        self._sock = sock
        self._label = f"{addr[0]}:{addr[1]}"   # "ip:port", for logs
        self._send_lock = threading.Lock()
        self._alive = True                      # False after a send error or close()

    @property
    def label(self):
        """The client's address as "ip:port", for logs."""
        return self._label

    def messages(self):
        """Yield decoded messages until the client closes the connection.
        Raises OSError on a socket error, ValueError on a protocol error."""
        decoder = LineDecoder(MAX_LINE)
        while True:
            chunk = self._sock.recv(RECV_SIZE)
            if not chunk:                       # empty read: the client closed
                return
            yield from decoder.feed(chunk)

    def send(self, msg):
        """Send one message. Errors are swallowed: a dead client is noticed
        and cleaned up by its own thread when its recv() fails."""
        data = encode(msg)
        with self._send_lock:
            if not self._alive:
                return
            try:
                self._sock.sendall(data)
            except OSError:
                self._alive = False

    def close(self):
        """Shut the socket down in both directions and release it."""
        self._alive = False
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass                                # already disconnected
        self._sock.close()
