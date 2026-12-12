"""Base class for the app's screens."""


class Screen:
    """One screen of the app. A subclass draws itself in draw() and handles
    input in on_key() / on_click(). Buttons are rebuilt every frame, so a
    click always hits what is currently on screen."""

    def __init__(self, app):
        self._app = app                 # the App: model, toasts, send(), show()
        self._buttons = []              # buttons drawn in the last frame

    def render(self, painter):
        """Draw one frame, collecting this frame's buttons."""
        self._buttons = []
        self.draw(painter)

    def on_show(self):
        """Called when the app switches to this screen."""
        self._buttons = []              # forget buttons from the last visit

    def draw(self, painter):
        """Draw the screen. Every subclass must implement this."""
        raise NotImplementedError

    def on_key(self, event):
        """Handle a key press. Does nothing unless a subclass overrides it."""

    def on_click(self, pos):
        """Click the button under `pos`. Returns True if one was clicked."""
        return any(b.click(pos) for b in self._buttons)

    def _button(self, painter, *args, **kwargs):
        """Draw a button and remember it for click handling."""
        self._buttons.append(painter.button(*args, **kwargs))
