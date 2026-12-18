# theme.py — Material Design 3 design system for the FOX GUI.
#
# Aggregates colors, fonts, and spacing into a Theme class, and provides
# the _styled_btn helper so every view builds buttons the same way.
#
# Example:
#     from theme import Theme, _styled_btn
#     theme = Theme()
#     btn = _styled_btn(parent, "Save", cmd, theme.colors["ACCENT"])

import tkinter as tk

from colors import (
    ACCENT,
    ACCENT_DARK,
    BG,
    BG_TABLE,
    BORDER,
    BTN_DANGER,
    BTN_NEUTRAL,
    ERROR_BG,
    ERROR_FG,
    FG_DARK,
    FG_LIGHT,
    MUTED,
    ROW_ALT,
    SUCCESS,
    WARN,
)
from fonts import (
    FONT_BOLD,
    FONT_MONO,
    FONT_NORMAL,
    FONT_SMALL,
    FONT_TITLE,
)
from spacing import (
    BTN_PADX,
    BTN_PADY,
    SPACING_L,
    SPACING_M,
    SPACING_S,
    SPACING_XS,
)


class Theme:
    """Aggregated design tokens. Instantiate once and pass around, or
    import module-level names directly."""

    def __init__(self):
        # Colors
        self.BG = BG
        self.BG_TABLE = BG_TABLE
        self.ACCENT = ACCENT
        self.ACCENT_DARK = ACCENT_DARK
        self.BTN_DANGER = BTN_DANGER
        self.BTN_NEUTRAL = BTN_NEUTRAL
        self.FG_LIGHT = FG_LIGHT
        self.FG_DARK = FG_DARK
        self.ROW_ALT = ROW_ALT
        self.BORDER = BORDER
        self.ERROR_BG = ERROR_BG
        self.ERROR_FG = ERROR_FG
        self.SUCCESS = SUCCESS
        self.WARN = WARN
        self.MUTED = MUTED

        # Fonts
        self.FONT_NORMAL = FONT_NORMAL
        self.FONT_BOLD = FONT_BOLD
        self.FONT_TITLE = FONT_TITLE
        self.FONT_SMALL = FONT_SMALL
        self.FONT_MONO = FONT_MONO

        # Spacing
        self.SPACING_XS = SPACING_XS
        self.SPACING_S = SPACING_S
        self.SPACING_M = SPACING_M
        self.SPACING_L = SPACING_L
        self.BTN_PADX = BTN_PADX
        self.BTN_PADY = BTN_PADY

    def colors(self):
        """Return all colors as a dict."""
        return {
            "BG": self.BG,
            "BG_TABLE": self.BG_TABLE,
            "ACCENT": self.ACCENT,
            "ACCENT_DARK": self.ACCENT_DARK,
            "BTN_DANGER": self.BTN_DANGER,
            "BTN_NEUTRAL": self.BTN_NEUTRAL,
            "FG_LIGHT": self.FG_LIGHT,
            "FG_DARK": self.FG_DARK,
            "ROW_ALT": self.ROW_ALT,
            "BORDER": self.BORDER,
            "ERROR_BG": self.ERROR_BG,
            "ERROR_FG": self.ERROR_FG,
            "SUCCESS": self.SUCCESS,
            "WARN": self.WARN,
            "MUTED": self.MUTED,
        }


def _styled_btn(parent, text, command, color=None, width=18):
    """Build a flat styled button consistent with the design system."""
    color = color or ACCENT
    btn = tk.Button(
        parent, text=text, command=command,
        bg=color, fg=FG_LIGHT, font=FONT_NORMAL,
        relief="flat", bd=0, padx=BTN_PADX, pady=BTN_PADY,
        cursor="hand2", width=width,
        activebackground=ACCENT_DARK, activeforeground=FG_LIGHT,
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=ACCENT_DARK if color == ACCENT else color))
    btn.bind("<Leave>", lambda e: btn.config(bg=color))
    return btn
