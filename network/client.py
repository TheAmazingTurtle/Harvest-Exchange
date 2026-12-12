"""The client side of the TCP connection."""

import queue
import socket
import threading

from .config import CONNECT_TIMEOUT, RECV_SIZE
from .framing import LineDecoder, encode
from .protocol import QUIT


class Network:
    """A TCP connection with a receiver thread. The thread decodes server
    messages into a queue, and the application's main loop (the pygame loop
    in the game) collects them with poll(), so it never blocks on recv()."""

    DISCONNECTED = "_DISCONNECTED"      # message type poll() reports on connection loss

    def __init__(self):
        self._sock = None               # the current socket, or None
        self._inbox = queue.Queue()     # (socket, message or None on disconnect)

    def connect(self, host, port):
        """Open a connection and start its receiver thread."""
        # Time out after CONNECT_TIMEOUT s while connecting, then block normally.
        sock = socket.create_connection((host, port), timeout=CONNECT_TIMEOUT)
        sock.settimeout(None)
        self._sock = sock
        threading.Thread(target=self._receive, args=(sock,), daemon=True).start()

    def poll(self):
        """Yield the messages received since the last call, one at a time.
        Losing the current connection yields {"type": DISCONNECTED}."""
        while True:
            try:
                sock, msg = self._inbox.get_nowait()
            except queue.Empty:
                return
            # Ignore anything from an older socket that was already closed.
            if sock is not self._sock:
                continue
            # None marks the end of the current connection.
            if msg is None:
                self._drop()
                msg = {"type": self.DISCONNECTED}
            yield msg

    def send(self, msg_type, **fields):
        """Send one message; does nothing when not connected."""
        if not self._sock:
            return
        try:
            self._sock.sendall(encode({"type": msg_type, **fields}))
        except OSError:
            pass                        # the receiver thread reports the disconnect

    def close(self, quit_msg=True):
        """Close the connection, saying QUIT first unless told not to."""
        if not self._sock:
            return
        if quit_msg:
            self.send(QUIT)
        self._drop()

    def _drop(self):
        """Close and forget the current socket."""
        try:
            self._sock.close()
        except OSError:
            pass
        self._sock = None

    def _receive(self, sock):
        """Receiver thread: decode messages from `sock` into the inbox."""
        decoder = LineDecoder()
        try:
            while True:
                chunk = sock.recv(RECV_SIZE)
                if not chunk:           # the server closed the connection
                    break
                for msg in decoder.feed(chunk):
                    self._inbox.put((sock, msg))
        except (OSError, ValueError):   # socket error or bad JSON
            pass
        # Tell the main loop this socket is finished.
        self._inbox.put((sock, None))
