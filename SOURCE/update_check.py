# update_check.py — background GitHub release check + update button.
#
# Queries https://api.github.com/repos/Ficusnt/KitsuKeisu/releases/latest in a
# daemon thread so the UI never blocks. If a newer release exists, shows a
# small "↻ Update" button; clicking it opens the releases page in the system
# browser. Network failures fail silently (no popups).

import json
import threading
import tkinter as tk
import urllib.request
import webbrowser

from colors import ACCENT, ON_PRIMARY


class UpdateCheckButton(tk.Button):
    """Small button that appears next to the version tag when a newer
    release is available on GitHub. Hidden by default."""

    def __init__(self, parent, current_version, on_open=None):
        super().__init__(
            parent,
            text="↻ Update",
            command=self._on_click,
            bg=ACCENT,
            fg=ON_PRIMARY,
            font=("Segoe UI", 9),
            relief="flat",
            bd=0,
            padx=6,
            pady=2,
            cursor="hand2",
        )
        self.current_version = current_version
        self.on_open = on_open or self._open_release
        self.pack_forget()  # hidden until we know an update exists

    # ------------------------------------------------------------------
    # Background check
    # ------------------------------------------------------------------

    def check(self):
        """Kick off the async version check. Safe to call from the main
        thread; the network request happens in a daemon thread."""
        thread = threading.Thread(target=self._fetch_latest, daemon=True)
        thread.start()

    def _fetch_latest(self):
        try:
            req = urllib.request.Request(
                "https://api.github.com/repos/Ficusnt/KitsuKeisu/releases/latest",
                headers={"Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            tag = data.get("tag_name", "")
            latest = tag.lstrip("v") if tag else ""
            if latest and self._is_newer(latest, self.current_version):
                self._show()
        except Exception:  # noqa: S110, BLE001 — silent failure on network/JSON errors is intended
            # Network down, rate-limited, bad JSON, etc. — silent failure.
            pass

    def _show(self):
        """Make the button visible. Must run on the main thread."""
        self.after(0, self.pack)

    # ------------------------------------------------------------------
    # Click handler
    # ------------------------------------------------------------------

    def _on_click(self):
        self.on_open()

    def _open_release(self):
        webbrowser.open("https://github.com/Ficusnt/KitsuKeisu/releases")

    # ------------------------------------------------------------------
    # Version comparison
    # ------------------------------------------------------------------

    @staticmethod
    def _is_newer(latest, current):
        """Return True if `latest` is newer than `current`. Both are
        dot-separated version strings like '2.0.4' or '2.0.3'."""
        try:
            latest_parts = [int(p) for p in latest.split(".")]
            current_parts = [int(p) for p in current.split(".")]
        except (ValueError, AttributeError):
            return False
        # Pad to same length
        n = max(len(latest_parts), len(current_parts))
        latest_parts += [0] * (n - len(latest_parts))
        current_parts += [0] * (n - len(current_parts))
        return latest_parts > current_parts
