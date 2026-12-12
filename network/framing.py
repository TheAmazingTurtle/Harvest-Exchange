"""Wire format shared by server and client: one JSON object per line.

TCP is a byte stream, so one recv() can return half a message or several
messages at once. LineDecoder buffers the bytes and returns whole messages.
"""

import json


def encode(msg):
    """Serialize one message as a newline-terminated JSON line."""
    # Compact separators keep messages small; json.dumps never emits a raw
    # newline, so "\n" can safely mark the end of a message.
    return (json.dumps(msg, separators=(",", ":")) + "\n").encode()


class LineDecoder:
    """Turns received byte chunks into decoded JSON messages."""

    def __init__(self, max_line=None):
        self._buffer = b""              # bytes received but not yet a full line
        self._max_line = max_line       # None = no limit

    def feed(self, chunk):
        """Add received bytes and yield every complete message in the buffer.

        Raises ValueError on invalid JSON, or when an unfinished line grows
        past max_line bytes.
        """
        self._buffer += chunk
        # Split off and decode each complete line; blank lines are ignored.
        while b"\n" in self._buffer:
            line, self._buffer = self._buffer.split(b"\n", 1)
            if line.strip():
                yield json.loads(line)
        # Whatever remains is an unfinished line. Refuse it if it is too long,
        # so a misbehaving peer cannot make the buffer grow without end.
        if self._max_line is not None and len(self._buffer) > self._max_line:
            raise ValueError("line too long")
