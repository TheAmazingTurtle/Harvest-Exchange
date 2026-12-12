"""Network settings shared by the server and the client.

Game values (tick length, crops, prices) live in game/config.py instead.
"""

# --- addresses --------------------------------------------------------------
SERVER_HOST = "0.0.0.0"     # the server listens on every network interface
CLIENT_HOST = "127.0.0.1"   # where the client connects by default
PORT = 5050                 # default TCP port

# --- sockets ----------------------------------------------------------------
RECV_SIZE = 4096            # bytes asked for in one recv() call
CONNECT_TIMEOUT = 5         # seconds the client waits for the TCP handshake

# --- framing ----------------------------------------------------------------
MAX_LINE = 4096             # bytes; a longer message line is a protocol error
