# colors.py — color palette for the FOX GUI.
#
# Single source of truth for every color used in the interface.
# Import from here (or from theme, which aggregates) rather than
# duplicating constants in another module.

BG           = "#f8fafc"   # app background — clean light slate
BG_TABLE     = "#ffffff"   # table / content background — pure white
ACCENT       = "#2563eb"   # primary buttons — vibrant blue
ACCENT_DARK  = "#1d4ed8"   # button hover — slightly deeper blue
BTN_DANGER   = "#dc2626"   # delete buttons — clear red
BTN_NEUTRAL  = "#64748b"   # secondary buttons — slate gray, distinct from accent
FG_LIGHT     = "#ffffff"   # text on colored buttons — pure white
FG_DARK      = "#0f172a"   # body text — near-black slate
ROW_ALT      = "#f1f5f9"   # zebra striping — very light slate
BORDER       = "#cbd5e1"   # entry borders — light slate
ERROR_BG     = "#fef2f2"   # invalid field background — very light red
ERROR_FG     = "#991b1b"   # error text — deep red
SUCCESS      = "#15803d"   # "up to date" indicator — deep green
WARN         = "#d97706"   # update-available indicator — amber
MUTED        = "#64748b"   # secondary text — slate
