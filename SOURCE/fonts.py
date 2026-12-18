# fonts.py — Material Design 3 type scale for the FOX GUI.
#
# Material Design 3 type scale:
# https://m3.material.io/styles/typography
#
# Font: Segoe UI (system font on Windows), falls back to system sans-serif

FONT_DISPLAY_LARGE = ("Segoe UI", 57, "bold")
FONT_DISPLAY_MEDIUM = ("Segoe UI", 45)
FONT_DISPLAY_SMALL = ("Segoe UI", 36)
FONT_HEADLINE_LARGE = ("Segoe UI", 32, "bold")
FONT_HEADLINE_MEDIUM = ("Segoe UI", 28)
FONT_HEADLINE_SMALL = ("Segoe UI", 24)
FONT_TITLE_LARGE = ("Segoe UI", 22, "bold")
FONT_TITLE_MEDIUM = ("Segoe UI", 16, "bold")
FONT_TITLE_SMALL = ("Segoe UI", 16)
FONT_BODY_LARGE = ("Segoe UI", 16)
FONT_BODY_MEDIUM = ("Segoe UI", 14)
FONT_BODY_SMALL = ("Segoe UI", 14)
FONT_LABEL_LARGE = ("Segoe UI", 14, "bold")
FONT_LABEL_MEDIUM = ("Segoe UI", 12, "bold")
FONT_LABEL_SMALL = ("Segoe UI", 11, "bold")

# Legacy names kept for backward compatibility
FONT_TITLE = FONT_TITLE_LARGE   # was 15, now 22
FONT_NORMAL = FONT_BODY_MEDIUM   # was 11, now 14
FONT_BOLD = FONT_BODY_MEDIUM     # was 11 bold, now 14 bold
FONT_SMALL = FONT_BODY_SMALL     # was 9, now 14 (body small)
FONT_MONO = ("Consolas", 10)     # technical text (version tags, etc.)