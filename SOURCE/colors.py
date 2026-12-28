import colorsys
import random

# colors.py — Material Design 3 color palette for the FOX GUI.
#
# Material Design 3 color system:
# https://m3.material.io/styles/color/key-colors
#
# Primary accent color is randomized on import so each run looks different.

# ── Core colors ──
# Primary accent color — randomized on import so each run looks different.
# Material Design 3 accent palette.
_PRIMARY_COLORS = [
    "#6750a4",  # Purple
    "#396eb3",  # Blue
    "#4a8c6e",  # Teal
    "#b3873b",  # Amber
    "#b3261e",  # Red
    "#7042a8",  # Deep Purple
    "#4e78a1",  # Steel Blue
    "#4c9a73",  # Emerald
    "#b08c3c",  # Gold
    "#c24a46",  # Crimson
]


def _rgb_to_luminance(r: float, g: float, b: float) -> float:
    """Relative luminance per WCAG (sRGB)."""

    def linear(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * linear(r) + 0.7152 * linear(g) + 0.0722 * linear(b)


def _luminance(hex_color: str) -> float:
    """Relative luminance of a hex color (0.0 to 1.0)."""
    h = hex_color.lstrip("#")
    r, g, b = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return _rgb_to_luminance(r, g, b)


def _contrast_color(hex_color: str) -> str:
    """Return '#ffffff' or '#000000' whichever contrasts better with hex_color."""
    return "#000000" if _luminance(hex_color) > 0.5 else "#ffffff"


def _darken(hex_color: str, factor: float = 0.3) -> str:
    """Darken a hex color by the given factor (0.0-1.0)."""
    hex_color = hex_color.lstrip("#")
    r, g, b = [int(hex_color[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = max(0, l * (1 - factor))
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}"


PRIMARY        = random.choice(_PRIMARY_COLORS)   # Primary accent color (randomized)
ACCENT_DARK    = _darken(PRIMARY, 0.25)           # Primary variant (darker)
ON_PRIMARY     = _contrast_color(PRIMARY)         # Text color on PRIMARY
PRIMARY_CONTAINER = "#eaddff"  # Primary container

SECONDARY      = "#625b71"   # Secondary
SECONDARY_CONTAINER = "#e7dfe8"  # Secondary container
ON_SECONDARY   = "#ffffff"   # On secondary

TERTIARY       = "#6d5f64"   # Tertiary
TERTIARY_CONTAINER = "#d7d3e4"  # Tertiary container
ON_TERTIARY    = "#ffffff"   # On tertiary

ERROR          = "#b3261e"   # Error
ERROR_CONTAINER = "#f9dedf"   # Error container
ON_ERROR       = "#ffffff"   # On error

# ── Surface system ──
BACKGROUND     = "#fffbfe"   # Surface / background
SURFACE        = "#fffbfe"   # Surface
SURFACE_DIM    = "#ddd7e0"   # Surface dim
SURFACE_BRIGHT = "#fffbfe"   # Surface bright
SURFACE_CONTAINER = "#faf2fd"  # Surface container
SURFACE_CONTAINER_LOW = "#fdf6fe"  # Surface container low
SURFACE_CONTAINER_HIGH = "#efdaf0"  # Surface container high

# ── Text & icons ──
ON_BACKGROUND  = "#1c1b1f"   # On background (body text)
ON_SURFACE     = "#1c1b1f"   # On surface
ON_SURFACE_VARIANT = "#49454f"  # On surface variant (secondary text)
MUTED          = "#49454f"   # Alias for on_surface_variant

# ── Borders & dividers ──
OUTLINE         = "#79747e"   # Outline
OUTLINE_VARIANT = "#cac4d0"   # Outline variant
BORDER          = OUTLINE     # Alias for backward compatibility

# ── App bar / navigation ──
PRIMARY_CONTAINER_LIGHT = "#eaddff"

# Deprecated names kept for backward compatibility (map to new names)
IS_WIN = False

# Legacy aliases (deprecated — use names above)
BG           = BACKGROUND       # app background
BG_TABLE     = SURFACE          # table / content background
ACCENT       = PRIMARY          # primary buttons
ACCENT_DARK  = _darken(PRIMARY, 0.25)   # Primary variant (darker)
BTN_DANGER   = ERROR            # delete buttons
BTN_NEUTRAL  = MUTED            # secondary buttons (dark enough on white bg)
FG_LIGHT     = ON_PRIMARY       # text on colored buttons
FG_DARK      = ON_BACKGROUND    # body text
ROW_ALT      = SURFACE_CONTAINER_LOW   # zebra striping
ROW_ACTIVE   = SURFACE_CONTAINER_HIGH  # highlighted row (active or hovered)
BORDER       = OUTLINE          # entry borders
ERROR_BG     = ERROR_CONTAINER  # invalid field background
ERROR_FG     = ON_ERROR         # error text
SUCCESS      = "#2e7d3d"        # "up to date" indicator (kept)
WARN         = "#d97706"        # update-available indicator (kept)