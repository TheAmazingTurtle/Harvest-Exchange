"""Application-layer protocol helpers: validating requests and refusing them.

Every message is a JSON object with a "type" field (see network/framing.py
for how messages are split on the TCP stream). Two message types belong to
the protocol itself rather than to any application:

    QUIT   C -> S   the client is leaving; the server closes the connection
    ERROR  S -> C   a request was refused; the connection stays open
"""

QUIT = "QUIT"
ERROR = "ERROR"


class Reject(Exception):
    """A request that is refused. Its text goes back to the client as an
    ERROR message, and the connection stays open."""

    def to_msg(self):
        """The ERROR message for this refusal."""
        return {"type": ERROR, "reason": str(self)}


class Request:
    """Wraps one decoded client message. Each accessor checks the field's type
    and raises Reject when it is wrong, so application code only sees clean
    values."""

    def __init__(self, msg):
        # Every message must be a JSON object, e.g. {"type": "PLANT", ...}.
        if not isinstance(msg, dict):
            raise Reject("message must be an object")
        self._msg = msg

    @property
    def kind(self):
        """The message type, e.g. "PLANT"."""
        return self._msg.get("type")

    def get(self, key):
        """A field's raw value, unchecked."""
        return self._msg.get(key)

    def integer(self, key, lo=None, hi=None):
        """A whole-number field, optionally within [lo, hi]."""
        value = self._msg.get(key)
        # bool is a subclass of int in Python, so reject it explicitly.
        if (not isinstance(value, int) or isinstance(value, bool)
                or (lo is not None and value < lo) or (hi is not None and value > hi)):
            raise Reject(f"bad {key}")
        return value

    def choice(self, key, allowed, what="value"):
        """A field whose value must be one of `allowed`."""
        value = self._msg.get(key)
        if value not in allowed:
            raise Reject(f"unknown {what} {value!r}")
        return value

    def text(self, key):
        """A text field with surrounding spaces removed ("" if missing)."""
        return str(self._msg.get(key) or "").strip()
