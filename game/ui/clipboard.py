"""Copy and paste text through the system clipboard (pygame.scrap)."""

import pygame


def copy_text(text):
    """Put `text` on the clipboard. Returns False if the clipboard is unavailable."""
    try:
        pygame.scrap.put_text(text)
        return True
    except pygame.error:
        return False


def paste_text():
    """The text on the clipboard, or "" if there is none or it is unavailable."""
    try:
        return pygame.scrap.get_text() or ""
    except pygame.error:
        return ""
