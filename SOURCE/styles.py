# styles.py — compatibility shim.
#
# Re-exports everything from the design-system modules (colors, fonts,
# spacing, theme) so existing `from styles import *` in gui.py keeps
# working without import changes. New code should import directly from
# colors.py, fonts.py, spacing.py, or theme.py.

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
    ROW_ACTIVE,
    ROW_ALT,
    SUCCESS,
    SURFACE_CONTAINER,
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
from theme import Theme, _styled_btn

__all__ = [
    "ACCENT",
    "ACCENT_DARK",
    "BG",
    "BG_TABLE",
    "BORDER",
    "BTN_DANGER",
    "BTN_NEUTRAL",
    "BTN_PADX",
    "BTN_PADY",
    "ERROR_BG",
    "ERROR_FG",
    "FG_DARK",
    "FG_LIGHT",
    "FONT_BOLD",
    "FONT_MONO",
    "FONT_NORMAL",
    "FONT_SMALL",
    "FONT_TITLE",
    "MUTED",
    "ROW_ACTIVE",
    "ROW_ALT",
    "SPACING_L",
    "SPACING_M",
    "SPACING_S",
    "SPACING_XS",
    "SUCCESS",
    "SURFACE_CONTAINER",
    "WARN",
    "Theme",
    "_styled_btn",
]