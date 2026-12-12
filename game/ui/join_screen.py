"""The first screen: choose New session or Reconnect, then fill in a short form."""

import time

import pygame

from .button import Button
from .clipboard import paste_text
from .icons import icon
from .screen import Screen
from .settings import BAD, GREEN_BTN, MUTED, PANEL, PANEL_HI, SELECT, TEXT, W

MENU, NEW, RECONNECT = "menu", "new", "reconnect"


class JoinScreen(Screen):
    """Starts on a menu with two large buttons, New session and Reconnect.
    Each opens a form: New session asks for a name, Reconnect for the farm
    code, and both for the server address."""

    # Fields of each form, in Tab order.
    FORMS = {NEW: ("name", "server"), RECONNECT: ("code", "server")}
    LABELS = {"name": "Name", "code": "Farm code", "server": "Server host:port"}
    SUBMIT = {NEW: "Start (Enter)", RECONNECT: "Reconnect (Enter)"}
    MAX_FIELD = 24                          # characters per field

    # The menu's two buttons: (mode, label, icon in game/ui/icons.py).
    CHOICES = ((NEW, "New session", "new"), (RECONNECT, "Reconnect", "reconnect"))
    ICON_SCALE = 5                          # 16 px icons drawn at 80 px
    BOX_W, BOX_H, BOX_GAP, BOX_TOP = 220, 180, 60, 220

    def __init__(self, app, server_address):
        super().__init__(app)
        self._values = {"name": "", "code": "", "server": server_address}
        self._mode = MENU
        self._choice = 0                    # menu button selected with the keyboard
        self._focus = None                  # form field receiving typed keys
        self._error = ""                    # shown under the form

    def show_error(self, text):
        self._error = text

    def prefill_code(self, code):
        """Open the Reconnect form with the farm code filled in, so
        reconnecting after a lost connection is one keypress."""
        self._values["code"] = code or ""
        self._mode, self._focus = RECONNECT, "code"

    # ------------------------------------------------------------- input --

    def on_key(self, e):
        if self._mode == MENU:
            self._menu_key(e)
        else:
            self._form_key(e)

    def _menu_key(self, e):
        """Left/Right: select a button. Enter: open it."""
        if e.key in (pygame.K_LEFT, pygame.K_a):
            self._choice = 0
        elif e.key in (pygame.K_RIGHT, pygame.K_d):
            self._choice = 1
        elif e.key == pygame.K_RETURN:
            self._open(self.CHOICES[self._choice][0])

    def _form_key(self, e):
        """Tab: next field. Enter: submit. Esc: back. Backspace: delete.
        Ctrl+V: paste. Other keys: type."""
        fields = self.FORMS[self._mode]
        f = self._focus
        if e.key == pygame.K_ESCAPE:
            self._open(MENU)
        elif e.key == pygame.K_TAB:
            self._focus = fields[(fields.index(f) + 1) % len(fields)]
        elif e.key == pygame.K_RETURN:
            self._submit()
        elif e.key == pygame.K_BACKSPACE:
            self._values[f] = self._values[f][:-1]
        elif e.key == pygame.K_v and e.mod & pygame.KMOD_CTRL:
            pasted = "".join(ch for ch in paste_text().strip() if ch.isprintable())
            self._values[f] = (self._values[f] + pasted)[:self.MAX_FIELD]
        elif e.unicode and e.unicode.isprintable() and len(self._values[f]) < self.MAX_FIELD:
            self._values[f] += e.unicode

    def on_click(self, pos):
        """A click on a field focuses it; a click on a button runs it."""
        if self._mode != MENU:
            for i, f in enumerate(self.FORMS[self._mode]):
                if self._field_rect(i).collidepoint(pos):
                    self._focus = f
        return super().on_click(pos)

    def _open(self, mode):
        """Switch between the menu and the two forms."""
        self._mode, self._error = mode, ""
        if mode != MENU:
            self._focus = self.FORMS[mode][0]

    def _submit(self):
        """Connect and send JOIN; show the error if connecting fails."""
        v = self._values
        if self._mode == NEW:
            self._error = self._app.join(v["server"], v["name"], "") or ""
        elif not v["code"].strip():
            self._error = "Enter your farm code"
        else:
            self._error = self._app.join(v["server"], "", v["code"]) or ""

    # ----------------------------------------------------------- drawing --

    def draw(self, p):
        p.text("Harvest Exchange", (W // 2, 120), SELECT, "big", center=True)
        if self._mode == MENU:
            p.text("A CMSC 137 mini-project", (W // 2, 170), MUTED, "small", center=True)
            self._draw_menu(p)
        else:
            self._draw_form(p)
        if self._error:
            p.text(self._error, (W // 2, 572), BAD, center=True)

    def _box_rect(self, i):
        """Rectangle of the i-th menu button."""
        left = W // 2 - self.BOX_W - self.BOX_GAP // 2
        return pygame.Rect(left + i * (self.BOX_W + self.BOX_GAP), self.BOX_TOP,
                           self.BOX_W, self.BOX_H)

    def _draw_menu(self, p):
        """Two outlined boxes with an icon inside and a label underneath."""
        # The box under the mouse becomes the selected one, as with the arrow keys.
        mouse = pygame.mouse.get_pos()
        for i in range(len(self.CHOICES)):
            if self._box_rect(i).collidepoint(mouse):
                self._choice = i
        for i, (mode, label, icon_name) in enumerate(self.CHOICES):
            r = self._box_rect(i)
            hot = i == self._choice
            p.rect(PANEL_HI if hot else PANEL, r, radius=6)
            p.rect(SELECT if hot else MUTED, r, width=4, radius=6)
            p.image(icon(icon_name, self.ICON_SCALE, TEXT if hot else MUTED), r.center,
                    center=True)
            p.text(label, (r.centerx, r.bottom + 34), TEXT if hot else MUTED, center=True)
            self._buttons.append(Button(r, label, lambda m=mode: self._open(m), True, PANEL))

    @staticmethod
    def _field_rect(i):
        """Rectangle of the i-th text field in a form."""
        return pygame.Rect(W // 2 - 170, 260 + i * 74, 340, 38)

    def _draw_form(self, p):
        """The current form's fields, its buttons and a hint."""
        subtitle = "Start a new farm" if self._mode == NEW else "Return to your farm"
        p.text(subtitle, (W // 2, 170), MUTED, "small", center=True)
        # Each field: label, box (lighter when focused), text and blinking cursor.
        for i, f in enumerate(self.FORMS[self._mode]):
            r = self._field_rect(i)
            p.text(self.LABELS[f], (r.x, r.y - 8), MUTED, "small", anchor="bottomleft")
            p.rect(PANEL_HI if self._focus == f else PANEL, r, radius=4)
            cursor = "|" if self._focus == f and time.time() % 1 < 0.5 else ""
            p.text(self._values[f] + cursor, (r.x + 10, r.centery), anchor="midleft")
        self._button(p, (W // 2 - 170, 430, 120, 40), "Back (Esc)", lambda: self._open(MENU))
        self._button(p, (W // 2 - 40, 430, 210, 40), self.SUBMIT[self._mode], self._submit,
                     color=GREEN_BTN)
        p.text("Tab switches field", (W // 2, 520), MUTED, "small", center=True)
