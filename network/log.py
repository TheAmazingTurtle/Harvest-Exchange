"""Timestamped console logging."""

import time


def log(text):
    """Print `text` with the current time. flush=True so lines appear at once
    even when the output is redirected to a file."""
    print(time.strftime("[%H:%M:%S]"), text, flush=True)
