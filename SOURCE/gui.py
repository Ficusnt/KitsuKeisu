"""
gui.py — Interfaz gráfica completa para FOX.
Diseño Material 3.

Una sola ventana: MainWindow alterna entre vistas (menú, editor de datos y
opciones de tabla/porcentaje) sin abrir ventanas separadas.

Flujo:
  Menú → DataEditor → TablaOptions → PDF → reset al menú
           → PercentOptions → PDF → reset al menú
"""

import datetime
import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from _save_dialog import SavePDFDialog
from styles import *
from update_check import UpdateCheckButton

# ---------------------------------------------------------------------------
# DPI / scaling for high-DPI displays (125%, 150%, 200%, etc.)
# ---------------------------------------------------------------------------

def _compute_dpi_scale():
    """Return the DPI scaling factor for the primary display.

    96 DPI  (100%) -> 1.0
    120 DPI (125%) -> 1.25
    144 DPI (150%) -> 1.5
    192 DPI (200%) -> 2.0
    """
    if sys.platform != "win32":
        return 1.0
    try:
        import ctypes
        user32 = ctypes.windll.user32
        hdc = user32.GetDC(0)
        if hdc:
            dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
            user32.ReleaseDC(0, hdc)
            if dpi:
                return dpi / 96.0
    except (OSError, AttributeError, ImportError):
        pass
    return 1.0


_DPI_SCALE = _compute_dpi_scale()


def _apply_dpi_awareness():
    """Tell Windows the app is DPI-aware so it doesn't bitmap-scale us.

    Tries, in order:
      1. SetProcessDpiAwarenessContext (Win 10 1607+, per-monitor V2)
      2. SetProcessDpiAwareness        (Win 8.1+, per-monitor)
      3. SetProcessDPIAware            (Vista+, system-aware)
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        ctypes.windll.user32.SetProcessDpiAwarenessContext(-4)
        return
    except (OSError, AttributeError, ImportError):
        pass
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
    except (OSError, AttributeError, ImportError):
        pass
    try:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()  # PROCESS_SYSTEM_DPI_AWARE
    except (OSError, AttributeError, ImportError):
        pass


_apply_dpi_awareness()

# Scale spacing constants for high-DPI displays. spacing.py values assume
# 96 DPI (1x); multiplying by _DPI_SCALE makes gaps/buttons readable on
# 125%/150%/200% displays.
if _DPI_SCALE != 1.0:
    SPACING_XS = max(1, int(SPACING_XS * _DPI_SCALE))
    SPACING_S = max(2, int(SPACING_S * _DPI_SCALE))
    SPACING_M = max(4, int(SPACING_M * _DPI_SCALE))
    SPACING_L = max(6, int(SPACING_L * _DPI_SCALE))
    if "SPACING_XL" in dir():
        SPACING_XL = max(8, int(SPACING_XL * _DPI_SCALE))
    if "SPACING_XXL" in dir():
        SPACING_XXL = max(10, int(SPACING_XXL * _DPI_SCALE))
    if "SPACING_XXXL" in dir():
        SPACING_XXXL = max(12, int(SPACING_XXXL * _DPI_SCALE))
    BTN_PADX = max(4, int(BTN_PADX * _DPI_SCALE))
    BTN_PADY = max(2, int(BTN_PADY * _DPI_SCALE))


def _draw_workflow_ribbon(parent, step):
    """Draws the visual progress indicator: Datos -> Opciones -> PDF"""
    ribbon = tk.Frame(parent, bg=BG)
    ribbon.pack(pady=(SPACING_L, SPACING_S), fill="x")

    steps = ["Datos", "Opciones", "PDF"]
    for i, name in enumerate(steps):
        color = ACCENT if i == step else SURFACE_CONTAINER
        fg = FG_LIGHT if i == step else MUTED
        weight = "bold" if i == step else "normal"
        lbl = tk.Label(ribbon, text=name, font=(FONT_TITLE[0], FONT_TITLE[1], weight),
                       bg=color, fg=fg,
                       padx=SPACING_L, pady=SPACING_S, relief="flat")
        lbl.pack(side="left", padx=SPACING_XS, expand=True, fill="x")

        if i < len(steps) - 1:
            arrow = tk.Label(ribbon, text="➔", font=FONT_BOLD, bg=BG, fg=MUTED)
            arrow.pack(side="left", padx=SPACING_XS)


def _styled_btn(parent, text, command, color=None, width=18):
    """Build a Material Design 3 filled button."""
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


def _outlined_btn(parent, text, command, color=None, width=18):
    """Build an outlined Material Design 3 button."""
    color = color or OUTLINE
    btn = tk.Button(
        parent, text=text, command=command,
        bg=BG, fg=color, font=FONT_NORMAL,
        relief="solid", bd=1, padx=BTN_PADX, pady=BTN_PADY,
        cursor="hand2", width=width,
        activebackground=SURFACE_CONTAINER_LOW, activeforeground=color,
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=SURFACE_CONTAINER_LOW))
    btn.bind("<Leave>", lambda e: btn.config(bg=BG))
    return btn


def _center(win, w, h):
    win.update_idletasks()
    x = (win.winfo_screenwidth() - w) // 2
    y = (win.winfo_screenheight() - h) // 2
    y = max(0, y)
    win.geometry(f"{w}x{h}+{x}+{y}")


def _open_pdf(path):
    """Open a PDF with the system default viewer (cross-platform)."""
    import subprocess
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except (OSError, subprocess.SubprocessError):
        pass


_fox_module = None


def _fox():
    """Import fox module — cached after first call."""
    global _fox_module
    if _fox_module is not None:
        return _fox_module
    src = os.path.dirname(os.path.abspath(__file__))
    if src not in sys.path:
        sys.path.insert(0, src)
    import fox
    _fox_module = fox
    return fox


_scraper_module = None


def _import_scraper():
    """Import scraper module — cached after first call."""
    global _scraper_module
    if _scraper_module is not None:
        return _scraper_module
    src = os.path.dirname(os.path.abspath(__file__))
    if src not in sys.path:
        sys.path.insert(0, src)
    import scraper
    _scraper_module = scraper
    return scraper


def _app_version():
    """Read the version from VERSION file."""
    try:
        with open(os.path.join(_fox().BASE_PATH, "VERSION"), "r", encoding="utf-8") as f:
            v = f.read().strip()
            if v:
                return v
    except OSError:
        pass
    return "2.0"


# ===========================================================================
# Credenciales de agendae.com.ar (primera ejecución)
# ===========================================================================

def _agendae_cfg_path():
    """Ruta de TABLAS/config.txt según el BASE_PATH del módulo fox."""
    return os.path.join(_fox().BASE_PATH, "TABLAS", "config.txt")


def _prompt_agendae_credentials(parent):
    """Pide al usuario sus credenciales de agendae.com.ar y las guarda
    en TABLAS/config.txt. Devuelve True si se escribió el archivo."""
    dlg = tk.Toplevel(parent)
    dlg.title("FOX — Credenciales de agendae.com.ar")
    dlg.configure(bg=BG)
    dlg.resizable(False, False)
    dlg.transient(parent)
    dlg.grab_set()

    tk.Label(dlg, text="Credenciales de agendae.com.ar", font=FONT_TITLE,
             bg=BG, fg=FG_DARK).pack(pady=(SPACING_L, SPACING_S))
    tk.Label(dlg, text="Ingresá tus credenciales de agendae.com.ar para poder actualizar las tablas.",
             font=FONT_NORMAL, bg=BG, fg=MUTED, wraplength=360,
             justify="center").pack(pady=(0, SPACING_L), padx=SPACING_L)

    form = tk.Frame(dlg, bg=BG)
    form.pack(padx=SPACING_M, pady=(0, SPACING_M))

    def _field(label, default=""):
        row = tk.Frame(form, bg=BG)
        row.pack(fill="x", pady=SPACING_XS)
        tk.Label(row, text=label, font=FONT_NORMAL, bg=BG, fg=FG_DARK,
                 width=15, anchor="w").pack(side="left")
        e = tk.Entry(row, font=FONT_NORMAL, width=30, relief="solid", bd=1)
        e.insert(0, default)
        e.pack(side="left", padx=SPACING_S)
        return e

    e_usuario = _field("Usuario")
    e_password = _field("Contraseña")
    e_url = _field("URL del sitio", "https://www.agendae.com.ar/")
    e_usuario.focus_set()

    resultado = {"ok": False}

    def _guardar():
        usuario = e_usuario.get().strip()
        password = e_password.get().strip()
        url = e_url.get().strip() or "https://www.agendae.com.ar/"
        if not usuario or not password:
            messagebox.showwarning("Datos incompletos",
                                   "Ingresá usuario y contraseña.", parent=dlg)
            return
        import configparser
        cfg = configparser.ConfigParser()
        cfg["agendae"] = {"usuario": usuario, "password": password, "url": url}
        try:
            with open(_agendae_cfg_path(), "w", encoding="utf-8") as f:
                cfg.write(f)
            resultado["ok"] = True
        except OSError as exc:
            messagebox.showerror("No se pudo guardar",
                                 f"No se pudo escribir {os.path.basename(_agendae_cfg_path())}:\n{exc}",
                                 parent=dlg)
            return
        dlg.destroy()

    def _cancelar():
        dlg.destroy()

    bb = tk.Frame(dlg, bg=BG)
    bb.pack(pady=(SPACING_L, SPACING_M))
    _styled_btn(bb, "Guardar y continuar", _guardar, ACCENT, 16).pack(side="left", padx=(0, SPACING_S))
    _styled_btn(bb, "Cancelar", _cancelar, BTN_NEUTRAL, 12).pack(side="left")

    dlg.wait_window(dlg)
    return resultado["ok"]


def _ensure_agendae_cfg(parent):
    """Si no existe TABLAS/config.txt, pide credenciales al usuario y las crea.
    Devuelve True si el archivo existe (ya estaba o se acaba de crear)."""
    if os.path.exists(_agendae_cfg_path()):
        return True
    return _prompt_agendae_credentials(parent)


# ===========================================================================
# DATA EDITOR
# ===========================================================================

class DataEditor(tk.Frame):
    """Editable table for editing (Fecha MM/AA, Capital) rows.

    Per-row buttons: X delete, ~ focus-fecha, + insert below.
    Bottom bar: Limpiar tabla | Cargar desde PDF  //  Cancelar | Continuar →
    Window auto-sizes to content (capped at 88% of screen height).
    MouseWheel works from anywhere inside the table area.
    """

    _MAX_H_FRAC = 0.88

    def __init__(self, parent, initial_rows=None,
                 on_continue=None, on_cancel=None, on_resize=None):
        super().__init__(parent, bg=BG)
        self._on_continue_cb = on_continue or (lambda rows: None)
        self._on_cancel_cb  = on_cancel  or (lambda: None)
        self._on_resize     = on_resize
        self._entries = []   # list of dicts, one per row
        self._active_row = None   # row dict that currently has focus
        self._hovered_row = None  # row dict currently under the mouse
        self._persist_after_id = None
        self._total_lbl = None
        self._chrome_h = None
        self._build_ui()
        # Queue rows for batched creation so the GUI stays responsive
        self._pending_rows = [(date, _fox().format_money(value)[1:])
                              for date, value in (initial_rows or [])]
        if not self._pending_rows:
            self._pending_rows.append(("", ""))
        self._add_row_batch()

    def _add_row_batch(self, batch_size=50):
        """Add rows in batches with after() callbacks so the GUI stays responsive."""
        for _ in range(batch_size):
            if not self._pending_rows:
                break
            date_val, cap_val = self._pending_rows.pop(0)
            self._add_row(date_val=date_val, cap_val=cap_val)
        if self._pending_rows:
            self.after(10, self._add_row_batch)
        else:
            self._renumber()
            self._update_total()
            self._chrome_h = None
            self._auto_resize()

    def _add_row(self, date_val="", cap_val="", insert_after=None):
        """Append a new row, or insert it immediately after insert_after index."""
        if insert_after is None:
            idx = len(self._entries)
        else:
            idx = insert_after + 1

        bg = self._row_bg(idx)
        frm = tk.Frame(self._rf, bg=bg)

        if insert_after is None or idx >= len(self._entries):
            frm.pack(fill="x", pady=1)
        else:
            frm.pack(fill="x", after=self._entries[insert_after]["frame"],
                     pady=SPACING_XS)

        num_lbl = tk.Label(frm, text=str(idx + 1), width=3, bg=bg,
                           fg=MUTED, font=FONT_SMALL, anchor="center")
        num_lbl.pack(side="left", padx=SPACING_XS, pady=SPACING_XS)

        fv = tk.StringVar(value=date_val)
        cv = tk.StringVar(value=cap_val)

        cv.trace_add("write", lambda *_: (self._persist_input(), self._update_total()))

        fe = tk.Entry(frm, textvariable=fv, font=FONT_NORMAL,
                      width=12, relief="solid", bd=1)
        fe.pack(side="left", padx=SPACING_XS, pady=SPACING_XS)

        ce = tk.Entry(frm, textvariable=cv, font=FONT_NORMAL,
                      width=20, relief="solid", bd=1, justify="right")
        ce.pack(side="left", padx=SPACING_XS, pady=SPACING_XS)
        ce.bind("<Tab>",    self._tab_from_capital)
        ce.bind("<Return>", self._enter_from_capital)
        # Arrow key navigation between rows.
        fe.bind("<Up>",    lambda e: self._focus_row_entry(idx, -1, "fecha_entry"))
        fe.bind("<Down>",  lambda e: self._focus_row_entry(idx, 1, "fecha_entry"))
        ce.bind("<Up>",    lambda e: self._focus_row_entry(idx, -1, "cap_entry"))
        ce.bind("<Down>",  lambda e: self._focus_row_entry(idx, 1, "cap_entry"))

        btn_del = tk.Button(frm, text="X", font=FONT_NORMAL,
                            bg=BTN_DANGER, fg=FG_LIGHT, relief="flat", bd=0,
                            padx=8, pady=0, cursor="hand2")
        btn_add = tk.Button(frm, text="+", font=FONT_NORMAL,
                            bg=ACCENT, fg=FG_LIGHT, relief="flat", bd=0,
                            padx=8, pady=0, cursor="hand2")
        # Buttons hidden by default — shown on row hover or when the row is active.
        btn_add.pack_forget()
        btn_del.pack_forget()

        row = {
            "frame":       frm,
            "num_lbl":     num_lbl,
            "fecha_var":   fv,
            "cap_var":     cv,
            "fecha_entry": fe,
            "cap_entry":   ce,
            "btn_del":     btn_del,
            "btn_add":     btn_add,
        }

        # Bind hover on frame + all descendants so buttons show on row hover.
        self._bind_row_hover(frm, row)
        # Bind scroll on row frame + all descendants so wheel works anywhere.
        self._bind_scroll_recursive(frm)
        # Bind focus on entries so buttons show when the row is being edited.
        fe.bind("<FocusIn>", lambda e: self._on_entry_focus_in(row))
        fe.bind("<FocusOut>", lambda e: self._on_entry_focus_out(row))
        ce.bind("<FocusIn>", lambda e: self._on_entry_focus_in(row))
        ce.bind("<FocusOut>", lambda e: self._on_entry_focus_out(row))

        self._entries.insert(idx, row)
        self._wire_row(idx)
        self.after(50, lambda: self._canvas.yview_moveto(1.0))

    def fit(self):
        """Resize the outer window to match this view's content."""
        self._auto_resize()

    def _escape(self):
        self._on_cancel_cb()

    def _persist_input(self):
        """Debounced write of current rows to input.txt for crash recovery."""
        if self._persist_after_id is not None:
            self.after_cancel(self._persist_after_id)
        self._persist_after_id = self.after(300, self._do_persist)

    def _do_persist(self):
        """Write current non-empty, valid rows to input.txt."""
        self._persist_after_id = None
        fox = _fox()
        rows = []
        for row in self._entries:
            fd = row["fecha_var"].get().strip()
            cd = row["cap_var"].get().strip()
            if fd and cd:
                try:
                    date = fox.normalize_date(fd)
                    value = fox.normalize_number(cd)
                    rows.append((date, value))
                except ValueError:
                    pass
        if rows:
            fox.write_input_file(rows)

    def _build_ui(self):
        _draw_workflow_ribbon(self, step=0)

        tk.Label(self, text="Datos a calcular", font=FONT_TITLE,
                 bg=BG, fg=FG_DARK).pack(pady=(SPACING_L, SPACING_XS))
        tk.Label(self, text="Fecha: MM/AA   Capital: número (ej. 15000 o 1.500,50)",
                 font=FONT_SMALL, bg=BG, fg=MUTED).pack(pady=(0, SPACING_XS))

        hdr = tk.Frame(self, bg=ACCENT)
        hdr.pack(fill="x", padx=SPACING_M)
        for txt, w in (("#", 3), ("Fecha", 10), ("Capital", 18), ("", 10)):
            tk.Label(hdr, text=txt, width=w, bg=ACCENT, fg=FG_LIGHT,
                     font=FONT_BOLD, anchor="w").pack(side="left",
                          padx=SPACING_XS, pady=SPACING_XS)

        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True, padx=SPACING_M, pady=(0, SPACING_XS))
        self._canvas = tk.Canvas(outer, bg=BG_TABLE, highlightthickness=1,
                                 highlightbackground=BORDER)
        sb = tk.Scrollbar(outer, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._rf = tk.Frame(self._canvas, bg=BG_TABLE)
        self._cw = self._canvas.create_window((0, 0), window=self._rf, anchor="nw")
        self._rf.bind("<Configure>", lambda e: self._canvas.configure(
            scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfig(
            self._cw, width=e.width))
        self._canvas.bind("<MouseWheel>", self._on_scroll)
        # Make the mouse wheel scroll the canvas from anywhere inside the
        # scrollable area (entries, rows, buttons), not just over the scrollbar.
        self._bind_scroll_recursive(self._rf)

        self._total_lbl = tk.Label(self, text="Total: $0,00", font=FONT_BOLD,
                                   bg=BG, fg=ACCENT, anchor="e")
        self._total_lbl.pack(fill="x", padx=SPACING_M, pady=(SPACING_XS, 0))

        bb = tk.Frame(self, bg=BG)
        bb.pack(fill="x", padx=SPACING_M, pady=(SPACING_XS, SPACING_L))
        _styled_btn(bb, "Limpiar tabla",    self._clear_all,   BTN_DANGER,  14).pack(side="left", padx=(0, SPACING_XS))
        _styled_btn(bb, "Cargar desde PDF", self._load_pdf,    BTN_NEUTRAL, 16).pack(side="left")
        tk.Frame(bb, bg=BG).pack(side="left", fill="x", expand=True)
        _styled_btn(bb, "Volver",           self._on_cancel_cb, BTN_NEUTRAL, 10).pack(side="left", padx=(0, SPACING_XS))
        _styled_btn(bb, "Continuar →",     self._on_continue, ACCENT,      14).pack(side="left")

    def _row_bg(self, idx):
        """Zebra stripe for a row at idx (used during creation, before the row
        is in _entries, so we can't check active/hover state yet)."""
        return BG_TABLE if idx % 2 == 0 else ROW_ALT

    def _get_row_bg(self, row):
        """Return the background color for a row, honoring active/hover state."""
        if row is self._active_row or row is self._hovered_row:
            return ROW_ACTIVE
        idx = self._entries.index(row)
        return BG_TABLE if idx % 2 == 0 else ROW_ALT

    def _refresh_row_bg(self, row):
        """Update the background of a single row's frame and number label."""
        bg = self._get_row_bg(row)
        row["frame"].config(bg=bg)
        row["num_lbl"].config(bg=bg)

    def _wire_row(self, idx):
        """Attach button commands for the row at idx."""
        row = self._entries[idx]

        def del_cmd(r=row):
            if len(self._entries) == 1:
                r["fecha_var"].set("")
                r["cap_var"].set("")
                r["fecha_entry"].focus_set()
                return
            r["frame"].destroy()
            self._entries.remove(r)
            self._renumber()
            self._recolor()
            self.after(60, self._auto_resize)
            self._update_total()

        def add_cmd(r=row):
            i = self._entries.index(r)
            self._add_row(insert_after=i)

        row["btn_del"].config(command=del_cmd)
        row["btn_add"].config(command=add_cmd)

    def _show_row_buttons(self, row):
        """Show the + / X buttons for a row (restores original pack order)."""
        row["btn_add"].pack(side="right", padx=(0, SPACING_XS), pady=SPACING_XS)
        row["btn_del"].pack(side="right", padx=(0, SPACING_XS), pady=SPACING_XS)

    def _hide_row_buttons(self, row):
        """Hide the + / X buttons for a row."""
        row["btn_add"].pack_forget()
        row["btn_del"].pack_forget()

    def _hide_row_buttons_if_not_active(self, row):
        """Hide buttons unless this row is the active (focused) row."""
        if self._active_row is not row:
            self._hide_row_buttons(row)

    def _bind_row_hover(self, widget, row):
        """Bind enter/leave on widget and all descendants for row button visibility."""
        widget.bind("<Enter>", lambda e: self._on_row_enter(row))
        widget.bind("<Leave>", lambda e: self._on_row_leave(row))
        for child in widget.winfo_children():
            self._bind_row_hover(child, row)

    def _on_row_enter(self, row):
        """Mouse entered a row — highlight it and show buttons."""
        self._hovered_row = row
        self._refresh_row_bg(row)
        self._show_row_buttons(row)

    def _on_row_leave(self, row):
        """Mouse left a row — un-highlight and hide buttons unless active."""
        if self._hovered_row is row:
            self._hovered_row = None
        self._refresh_row_bg(row)
        self._hide_row_buttons_if_not_active(row)

    def _on_entry_focus_in(self, row):
        """Entry gained focus — mark row active and show buttons."""
        self._active_row = row
        self._refresh_row_bg(row)
        self._show_row_buttons(row)

    def _on_entry_focus_out(self, row):
        """Entry lost focus — clear active state and hide buttons unless hovering."""
        if self._active_row is row:
            self._active_row = None
        self._refresh_row_bg(row)
        self._hide_row_buttons_if_not_active(row)

    def _renumber(self):
        for i, row in enumerate(self._entries):
            row["num_lbl"].config(text=str(i + 1))

    def _recolor(self):
        for i, row in enumerate(self._entries):
            bg = self._get_row_bg(row)
            row["frame"].config(bg=bg)
            row["num_lbl"].config(bg=bg)

    def _on_scroll(self, event):
        if event.delta:
            units = -1 * (event.delta // 120)
        elif event.num == 4:
            units = -1
        elif event.num == 5:
            units = 1
        else:
            return
        first, last = self._canvas.yview()
        if units < 0 and first <= 0:
            return
        if units > 0 and last >= 1:
            return
        self._canvas.yview_scroll(units, "units")

    def _bind_scroll_recursive(self, widget):
        """Bind MouseWheel on widget and all its descendants."""
        widget.bind("<MouseWheel>", self._on_scroll)
        widget.bind("<Button-4>", self._on_scroll)
        widget.bind("<Button-5>", self._on_scroll)
        for child in widget.winfo_children():
            self._bind_scroll_recursive(child)

    def _auto_resize(self):
        self.update_idletasks()
        max_h = int(self.winfo_screenheight() * self._MAX_H_FRAC)
        if self._chrome_h is None:
            self._chrome_h = self.winfo_reqheight() - self._canvas.winfo_reqheight()
        avail_content = max(max_h - self._chrome_h, 50)
        content_h = min(self._rf.winfo_reqheight(), avail_content)
        self._canvas.configure(height=content_h)
        w = max(self.winfo_reqwidth(), self._rf.winfo_reqwidth() + 60)
        w = min(w, int(self.winfo_screenwidth() * 0.95))
        w = max(w, 420)
        h = self._chrome_h + content_h
        h = max(h, 320)
        if self._on_resize:
            self._on_resize(w, h)

    def _update_total(self):
        """Sum all capital entries and update the total label."""
        if not self._total_lbl:
            return
        fox = _fox()
        total = 0.0
        for row in self._entries:
            try:
                val = fox.normalize_number(row["cap_var"].get())
                total += val
            except ValueError:
                pass
        self._total_lbl.config(text=f"Total: {fox.format_money(total)}")

    def _tab_from_capital(self, event):
        """Tab on last row appends a new row; elsewhere moves focus normally."""
        for i, row in enumerate(self._entries):
            if row["cap_entry"] is event.widget:
                if i == len(self._entries) - 1:
                    self._add_row()
                    self.after(80, lambda: self._entries[-1]["fecha_entry"].focus_set())
                    return "break"
                break

    def _enter_from_capital(self, event):
        """Enter always inserts a new row immediately after the current one."""
        for i, row in enumerate(self._entries):
            if row["cap_entry"] is event.widget:
                self._add_row(insert_after=i)
                self.after(80, lambda i=i: self._entries[i + 1]["fecha_entry"].focus_set())
                return "break"

    def _focus_row_entry(self, idx, offset, entry_key):
        """Move focus to entry_key (fecha_entry/cap_entry) of row idx+offset."""
        target = idx + offset
        if 0 <= target < len(self._entries):
            entry = self._entries[target][entry_key]
            entry.focus_set()
            entry.icursor("end")
        return "break"

    def _clear_all(self):
        if not messagebox.askyesno("Limpiar tabla",
                                   "Eliminar todas las filas?",
                                   parent=self):
            return
        for row in self._entries:
            row["frame"].destroy()
        self._entries.clear()
        self._canvas.yview_moveto(0.0)
        self._add_row()
        self._update_total()

    def _load_pdf(self):
        fox = _fox()
        planillas = os.path.join(fox.BASE_PATH, "PLANILLAS")
        os.makedirs(planillas, exist_ok=True)
        pdf_path = filedialog.askopenfilename(
            title="Seleccionar PDF",
            initialdir=planillas,
            filetypes=[("Archivos PDF", "*.pdf"), ("Todos", "*.*")],
            parent=self,
        )
        if not pdf_path:
            return
        try:
            rows = fox.load_input_from_pdf(pdf_path)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Error", f"No se pudo leer el PDF:\n{exc}", parent=self)
            return
        if not rows:
            messagebox.showerror(
                "PDF incompatible",
                "El PDF no contiene datos compatibles con este programa.",
                parent=self)
            return
        for row in self._entries:
            row["frame"].destroy()
        self._entries.clear()
        for date, value in rows:
            self._add_row(date_val=date, cap_val=fox.format_money(value)[1:])
        self._update_total()
        self.master._last_loaded_filename = pdf_path

    def _on_continue(self):
        fox    = _fox()
        rows   = []
        errors = False
        for row in self._entries:
            fd = row["fecha_var"].get().strip()
            cd = row["cap_var"].get().strip()
            if not fd and not cd:
                continue
            ok_f = ok_c = True
            fe = row["fecha_entry"]
            ce = row["cap_entry"]
            try:
                fn = fox.normalize_date(fd)
                fe.config(bg=BG_TABLE)
            except ValueError:
                fe.config(bg=ERROR_BG); ok_f = False; errors = True
            try:
                cn = fox.normalize_number(cd)
                ce.config(bg=BG_TABLE)
            except ValueError:
                ce.config(bg=ERROR_BG); ok_c = False; errors = True
            if ok_f and ok_c:
                rows.append((fn, cn))
        if errors:
            messagebox.showerror(
                "Error en los datos",
                "Hay celdas en rojo con valores inválidos.\n\n"
                "Fecha: formato MM/AA (ej. 03/24)\n"
                "Capital: número (ej. 15000 o 1.500,50)",
                parent=self)
            return
        if not rows:
            messagebox.showerror("Sin datos", "Ingrese al menos una fila.", parent=self)
            return
        self._on_continue_cb(fox.sort_by_month(rows))


# ===========================================================================
# TABLA OPTIONS
# ===========================================================================

class TablaOptions(tk.Frame):
    def __init__(self, parent, input_rows,
                 on_back=None, on_done=None, on_resize=None):
        super().__init__(parent, bg=BG)
        self._on_back_cb = on_back or (lambda: None)
        self._on_done_cb = on_done or (lambda: None)
        self._on_resize  = on_resize
        self._rows = input_rows
        self._csvs = _fox().get_csv_files()
        self._build_ui()

    def fit(self):
        self.update_idletasks()
        w = max(self.winfo_reqwidth(), 480)
        h = self.winfo_reqheight()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = min(w, int(sw * 0.95))
        h = min(h, int(sh * 0.95))
        w = max(w, 420)
        h = max(h, 400)
        if self._on_resize:
            self._on_resize(w, h)

    def _escape(self):
        self._on_back_cb()

    def _build_ui(self):
        _draw_workflow_ribbon(self, step=1)

        tk.Label(self, text="Seleccionar tabla (CSV)", font=FONT_TITLE,
                 bg=BG, fg=FG_DARK).pack(pady=(SPACING_L, SPACING_S))

        if not self._csvs:
            tk.Label(self, text="No se encontraron archivos CSV en la carpeta TABLAS.",
                     font=FONT_NORMAL, bg=BG, fg=ERROR_FG, wraplength=400).pack(pady=SPACING_L)
            _styled_btn(self, "Cerrar", self._on_back_cb, BTN_NEUTRAL, 12).pack()
            return

        lf = tk.Frame(self, bg=BG)
        lf.pack(padx=SPACING_M, fill="x")
        tk.Label(lf, text="Tabla:", font=FONT_BOLD, bg=BG, fg=FG_DARK).pack(anchor="w")

        lbf = tk.Frame(lf, bg=BG)
        lbf.pack(fill="x", pady=(SPACING_XS, SPACING_S))
        sb = tk.Scrollbar(lbf, orient="vertical")
        self._lb = tk.Listbox(lbf, font=FONT_NORMAL, height=7,
                              yscrollcommand=sb.set, selectmode="single",
                              relief="solid", bd=1, activestyle="dotbox",
                              selectbackground=ACCENT, selectforeground=FG_LIGHT)
        sb.config(command=self._lb.yview)
        sb.pack(side="right", fill="y")
        self._lb.pack(side="left", fill="x", expand=True)
        for f in self._csvs:
            self._lb.insert("end", f)
        self._lb.selection_set(0)

        mf = tk.Frame(self, bg=BG)
        mf.pack(padx=SPACING_M, fill="x", pady=(0, SPACING_L))
        tk.Label(mf, text="Multiplicador global:", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).pack(anchor="w")
        self._mv = tk.StringVar(value="1")
        tk.Entry(mf, textvariable=self._mv, font=FONT_NORMAL,
                 width=10, relief="solid", bd=1).pack(anchor="w", pady=(SPACING_XS, 0))

        bb = tk.Frame(self, bg=BG)
        bb.pack(padx=SPACING_M, fill="x", pady=(0, SPACING_L))
        _styled_btn(bb, "Generar PDF", self._generate, ACCENT,      14).pack(side="right")
        _styled_btn(bb, "Volver",      self._on_back_cb, BTN_NEUTRAL, 10).pack(side="right", padx=(0, SPACING_S))

    def _generate(self):
        sel = self._lb.curselection()
        if not sel:
            messagebox.showerror("Sin selección", "Seleccione un CSV.", parent=self)
            return
        try:
            mult = float(self._mv.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Error", "El multiplicador debe ser un número.", parent=self)
            return

        suggested = getattr(self.master, "_last_loaded_filename", "") or ""
        selected_csv = self._lb.get(sel[0]) if sel else None
        current_mult = mult

        def handle_pdf_data(data):
            admin, edif, unid = data
            filename = f"{admin} - {edif} - {unid}".strip().replace("  ", " ")
            if not filename:
                filename = "Reporte"
            filename = f"{filename} (tabla)"
            res_file = _fox().from_tabla(
                self._rows, selected_csv, current_mult,
                filename, admin, edif, unid
            )
            self.master._last_loaded_filename = res_file
            messagebox.showinfo("Listo", f"PDF generado:\n{os.path.basename(res_file)}", parent=self)
            _open_pdf(res_file)
            self.master._generate_done()

        for widget in self.winfo_children():
            widget.destroy()

        dlg = SavePDFDialog(self, suggested, on_ok=handle_pdf_data, on_back=self._build_ui)
        dlg.pack(fill="both", expand=True)
class PercentOptions(tk.Frame):
    def __init__(self, parent, input_rows,
                 on_back=None, on_done=None, on_resize=None):
        super().__init__(parent, bg=BG)
        self._on_back_cb = on_back or (lambda: None)
        self._on_done_cb = on_done or (lambda: None)
        self._on_resize  = on_resize
        self._rows = input_rows
        self._build_ui()

    def fit(self):
        self.update_idletasks()
        w = max(self.winfo_reqwidth(), 420)
        h = self.winfo_reqheight()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = min(w, int(sw * 0.95))
        h = min(h, int(sh * 0.95))
        w = max(w, 420)
        h = max(h, 400)
        if self._on_resize:
            self._on_resize(w, h)

    def _escape(self):
        self._on_back_cb()

    def _build_ui(self):
        _draw_workflow_ribbon(self, step=1)

        tk.Label(self, text="Cálculo por porcentaje", font=FONT_TITLE,
                 bg=BG, fg=FG_DARK).pack(pady=(SPACING_L, SPACING_S))
        form = tk.Frame(self, bg=BG)
        form.pack(padx=SPACING_L, fill="x")

        tk.Label(form, text="Porcentaje base mensual (%):", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).grid(row=0, column=0, sticky="w", pady=(0, SPACING_XS))
        self._pv = tk.StringVar()
        tk.Entry(form, textvariable=self._pv, font=FONT_NORMAL,
                 width=12, relief="solid", bd=1).grid(row=1, column=0, sticky="w", pady=(0, SPACING_M))

        tk.Label(form, text="Desplazar mes:", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).grid(row=2, column=0, sticky="w", pady=(0, SPACING_XS))
        tk.Label(form, text="(0 = mes actual, +2 = dos meses adelante, -1 = mes anterior)",
                 font=FONT_SMALL, bg=BG, fg=MUTED, wraplength=340,
                 justify="left").grid(row=3, column=0, sticky="w", pady=(0, SPACING_S))
        self._sv = tk.StringVar(value="0")
        tk.Entry(form, textvariable=self._sv, font=FONT_NORMAL,
                 width=8, relief="solid", bd=1).grid(row=4, column=0, sticky="w")

        bb = tk.Frame(self, bg=BG)
        bb.pack(padx=SPACING_L, fill="x", pady=(SPACING_L, SPACING_L))
        _styled_btn(bb, "Generar PDF", self._generate, ACCENT,      14).pack(side="right")
        _styled_btn(bb, "Volver",      self._on_back_cb, BTN_NEUTRAL, 10).pack(side="right", padx=(0, SPACING_S))

    def _generate(self):
        try:
            pct = float(self._pv.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Error",
                                 "Ingrese un porcentaje válido (ej. 5 o 3,5).", parent=self)
            return

        shift_raw = self._sv.get().strip()
        shift = 0
        if shift_raw and shift_raw not in ("0", "+0", "-0"):
            try:
                shift = int(shift_raw)
            except ValueError:
                messagebox.showerror("Error",
                                     "Desplazar mes debe ser un número entero (ej. 0, 2, -1).",
                                     parent=self)
                return
            if abs(shift) > 120 and not messagebox.askyesno(
                    "Desplazamiento inusual",
                    f"El desplazamiento es de {shift} meses ({abs(shift) // 12} años aprox.).\n"
                    "¿Continuar de todas formas?",
                    parent=self):
                return

        today = datetime.now()
        total_months = (today.year * 12 + today.month - 1) + shift
        ref_year  = total_months // 12
        ref_month = total_months % 12 + 1
        ref_date  = datetime(ref_year, ref_month, 1)

        suggested = getattr(self.master, "_last_loaded_filename", "") or ""
        current_pct = pct
        current_ref_date = ref_date

        def handle_pdf_data(data):
            admin, edif, unid = data
            filename = f"{admin} - {edif} - {unid}".strip().replace("  ", " ")
            if not filename:
                filename = "Reporte"
            filename = f"{filename} (porcentaje)"

            try:
                path = _fox().from_percent(
                    self._rows,
                    current_pct,
                    current_ref_date,
                    filename,
                    admin, edif, unid
                )
                self.master._last_loaded_filename = path
                messagebox.showinfo("Listo", f"PDF generado:\n\n{path}", parent=self)
                _open_pdf(path)
                self._on_done_cb()
            except (OSError, tk.TclError) as exc:
                messagebox.showerror("Error al generar PDF", str(exc), parent=self)

        for widget in self.winfo_children():
            widget.destroy()

        dlg = SavePDFDialog(self, suggested, on_ok=handle_pdf_data, on_back=self._build_ui)
        dlg.pack(fill="both", expand=True)


# ===========================================================================
# SCRAPER CONFIG
# ===========================================================================

class ScraperConfig(tk.Frame):
    """Editor para TABLAS/config.txt: retención, lista de tablas y ejecución del scraper.

    Modelado sobre DataEditor: filas scrollables con Nombre y URL, botones + / - en
    cada fila, y guardado automático (debounced) de config.txt en cada cambio.
    """

    _MAX_H_FRAC = 0.88

    def __init__(self, parent, on_back=None, on_done=None, on_resize=None):
        super().__init__(parent, bg=BG)
        self._on_back_cb = on_back or (lambda: None)
        self._on_done_cb = on_done or (lambda: None)
        self._on_resize = on_resize
        self._entries = []   # list of dicts, one per row
        self._active_row = None   # row dict that currently has focus
        self._persist_after_id = None
        self._ret_var = None
        self._chrome_h = None
        self._build_ui()
        self._load_config()
        # Siempre dejar una fila vacía al final para agregar nuevas entradas
        self._add_row()
        self._chrome_h = None

    def fit(self):
        """Resize the outer master window to match this view's content."""
        self._auto_resize()

    def _escape(self):
        self._on_back_cb()

    # ------------------------------------------------------------------
    # Crash-recovery persistence (auto-save config.txt on any change)
    # ------------------------------------------------------------------
    def _persist_config(self):
        """Debounced write of current rows + retention to config.txt."""
        if self._persist_after_id is not None:
            self.after_cancel(self._persist_after_id)
        self._persist_after_id = self.after(300, self._do_persist)

    def _do_persist(self):
        """Write current retention and rows to config.txt."""
        self._persist_after_id = None
        try:
            retencion = int(self._ret_var.get().strip())
        except ValueError:
            retencion = 6
            self._ret_var.set("6")
        scraper = _import_scraper()
        rows = []
        for row in self._entries:
            name = row["name_var"].get().strip()
            url = row["url_var"].get().strip()
            if name and url:
                rows.append({"name": name, "url": url})
        try:
            scraper.guardar_configuracion(retencion, rows)
        except OSError:
            pass  # best effort; config will be retried on next change

    def _on_entry_change(self):
        """Called when any row field changes: persist, recolor, and ensure an empty row at the bottom."""
        self._persist_config()
        self._recolor()
        # Si la última fila tiene contenido, agregar una vacía después
        if self._entries:
            last = self._entries[-1]
            if last["name_var"].get().strip() and last["url_var"].get().strip():
                self._add_row()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------
    def _build_ui(self):
        _draw_workflow_ribbon(self, step=2)

        tk.Label(self, text="Configuración del scraper", font=FONT_TITLE,
                 bg=BG, fg=FG_DARK).pack(pady=(SPACING_L, SPACING_XS))
        tk.Label(self, text="Editar TABLAS/config.txt", font=FONT_SMALL,
                 bg=BG, fg=MUTED).pack(pady=(0, SPACING_S))

        tk.Label(self, text="Tablas configuradas:", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).pack(anchor="w", padx=SPACING_M, pady=(SPACING_M, SPACING_XS))

        # Header — extra column for the action buttons
        hdr = tk.Frame(self, bg=ACCENT)
        hdr.pack(fill="x", padx=SPACING_M)
        for txt, w in (("Nombre", 22), ("URL", 44), ("", 10)):
            tk.Label(hdr, text=txt, width=w, bg=ACCENT, fg=FG_LIGHT,
                     font=FONT_BOLD, anchor="w").pack(side="left", padx=SPACING_XS, pady=SPACING_XS)

        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True, padx=SPACING_M, pady=(0, SPACING_XS))
        self._canvas = tk.Canvas(outer, bg=BG_TABLE, highlightthickness=1,
                                 highlightbackground=BORDER)
        sb = tk.Scrollbar(outer, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)

        self._rf = tk.Frame(self._canvas, bg=BG_TABLE)
        self._cw = self._canvas.create_window((0, 0), window=self._rf, anchor="nw")
        self._rf.bind("<Configure>", lambda e: self._canvas.configure(
            scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfig(
            self._cw, width=e.width))
        self._canvas.bind("<MouseWheel>", self._on_scroll)
        # Make the mouse wheel scroll the canvas from anywhere inside the
        # scrollable area (entries, rows, buttons), not just over the scrollbar.
        self._bind_scroll_recursive(self._rf)

        # Retención (debajo de las tablas)
        rf = tk.Frame(self, bg=BG)
        rf.pack(fill="x", padx=SPACING_M, pady=(SPACING_M, 0))
        tk.Label(rf, text="Retención de snapshots (meses):", font=FONT_BOLD,
                 bg=BG, fg=FG_DARK).pack(anchor="w")
        self._ret_var = tk.StringVar(value="6")
        tk.Entry(rf, textvariable=self._ret_var, font=FONT_NORMAL,
                 width=10, relief="solid", bd=1).pack(anchor="w", pady=(SPACING_XS, 0))
        self._ret_var.trace_add("write", lambda *_: self._on_entry_change())

        # Barra inferior
        bb = tk.Frame(self, bg=BG)
        bb.pack(fill="x", padx=SPACING_M, pady=(SPACING_XS, SPACING_L))
        _styled_btn(bb, "Volver", self._on_back_cb, BTN_NEUTRAL, 10).pack(side="right", padx=(0, SPACING_S))
        _styled_btn(bb, "Ejecutar scraper ahora", self._run_scraper, ACCENT, 16).pack(side="right")

    # ------------------------------------------------------------------
    # Row management
    # ------------------------------------------------------------------
    def _row_bg(self, idx):
        """Zebra stripe for a row at idx (used during creation, before the row
        is in _entries, so we can't check active/hover state yet)."""
        return BG_TABLE if idx % 2 == 0 else ROW_ALT

    def _get_row_bg(self, row):
        """Return the background color for a row, honoring active/hover state."""
        if row is self._active_row or row is self._hovered_row:
            return ROW_ACTIVE
        idx = self._entries.index(row)
        return BG_TABLE if idx % 2 == 0 else ROW_ALT

    def _refresh_row_bg(self, row):
        """Update the background of a single row's frame."""
        bg = self._get_row_bg(row)
        row["frame"].config(bg=bg)

    def _add_row(self, name_val="", url_val="", insert_after=None):
        """Append a new row, or insert it immediately after insert_after index."""
        if insert_after is None:
            idx = len(self._entries)
        else:
            idx = insert_after + 1

        bg = self._row_bg(idx)
        frm = tk.Frame(self._rf, bg=bg)

        if insert_after is None or idx >= len(self._entries):
            frm.pack(fill="x")
        else:
            frm.pack(fill="x", after=self._entries[insert_after]["frame"])

        nv = tk.StringVar(value=name_val)
        uv = tk.StringVar(value=url_val)
        nv.trace_add("write", lambda *_: self._on_entry_change())
        uv.trace_add("write", lambda *_: self._on_entry_change())

        ne = tk.Entry(frm, textvariable=nv, font=FONT_NORMAL,
                      width=22, relief="solid", bd=1)
        ne.pack(side="left", padx=SPACING_XS, pady=SPACING_XS)

        ue = tk.Entry(frm, textvariable=uv, font=FONT_NORMAL,
                      width=44, relief="solid", bd=1)
        ue.pack(side="left", padx=SPACING_XS, pady=SPACING_XS)

        btn_del = tk.Button(frm, text="-", font=FONT_NORMAL,
                            bg=BTN_DANGER, fg=FG_LIGHT, relief="flat", bd=0,
                            padx=5, pady=0, cursor="hand2")
        btn_add = tk.Button(frm, text="+", font=FONT_NORMAL,
                            bg=ACCENT, fg=FG_LIGHT, relief="flat", bd=0,
                            padx=5, pady=0, cursor="hand2")
        # Buttons hidden by default — shown on row hover or when the row is active.
        btn_add.pack_forget()
        btn_del.pack_forget()

        row = {
            "frame": frm,
            "name_var": nv,
            "url_var": uv,
            "name_entry": ne,
            "url_entry": ue,
            "btn_del": btn_del,
            "btn_add": btn_add,
        }

        # Bind hover on frame + all descendants so buttons show on row hover.
        self._bind_row_hover(frm, row)
        # Bind scroll on row frame + all descendants so wheel works anywhere.
        self._bind_scroll_recursive(frm)
        # Bind focus on entries so buttons show when the row is being edited.
        ne.bind("<FocusIn>", lambda e: self._on_entry_focus_in(row))
        ne.bind("<FocusOut>", lambda e: self._on_entry_focus_out(row))
        ue.bind("<FocusIn>", lambda e: self._on_entry_focus_in(row))
        ue.bind("<FocusOut>", lambda e: self._on_entry_focus_out(row))

        self._entries.insert(idx, row)
        self._wire_row(idx)
        self.after(50, lambda: self._canvas.yview_moveto(1.0))

    def _wire_row(self, idx):
        """Attach button commands for the row at idx."""
        row = self._entries[idx]

        def del_cmd(r=row, i=idx):
            if len(self._entries) == 1:
                r["name_var"].set("")
                r["url_var"].set("")
                r["name_entry"].focus_set()
                return
            r["frame"].destroy()
            self._entries.remove(r)
            self._renumber()
            self._recolor()
            self._persist_config()
            self.after(60, self._auto_resize)

        def add_cmd(r=row):
            i = self._entries.index(r)
            self._add_row(insert_after=i)

        row["btn_del"].config(command=del_cmd)
        row["btn_add"].config(command=add_cmd)

    def _show_row_buttons(self, row):
        """Show the + / - buttons for a row (restores original pack order)."""
        row["btn_add"].pack(side="right", padx=(0, SPACING_XS), pady=SPACING_XS)
        row["btn_del"].pack(side="right", padx=(0, SPACING_XS), pady=SPACING_XS)

    def _hide_row_buttons(self, row):
        """Hide the + / - buttons for a row."""
        row["btn_add"].pack_forget()
        row["btn_del"].pack_forget()

    def _hide_row_buttons_if_not_active(self, row):
        """Hide buttons unless this row is the active (focused) row."""
        if self._active_row is not row:
            self._hide_row_buttons(row)

    def _bind_row_hover(self, widget, row):
        """Bind enter/leave on widget and all descendants for row button visibility."""
        widget.bind("<Enter>", lambda e: self._on_row_enter(row))
        widget.bind("<Leave>", lambda e: self._on_row_leave(row))
        for child in widget.winfo_children():
            self._bind_row_hover(child, row)

    def _on_row_enter(self, row):
        """Mouse entered a row — highlight it and show buttons."""
        self._hovered_row = row
        self._refresh_row_bg(row)
        self._show_row_buttons(row)

    def _on_row_leave(self, row):
        """Mouse left a row — un-highlight and hide buttons unless active."""
        if self._hovered_row is row:
            self._hovered_row = None
        self._refresh_row_bg(row)
        self._hide_row_buttons_if_not_active(row)

    def _on_entry_focus_in(self, row):
        """Entry gained focus — mark row active and show buttons."""
        self._active_row = row
        self._refresh_row_bg(row)
        self._show_row_buttons(row)

    def _on_entry_focus_out(self, row):
        """Entry lost focus — clear active state and hide buttons unless hovering."""
        if self._active_row is row:
            self._active_row = None
        self._refresh_row_bg(row)
        self._hide_row_buttons_if_not_active(row)

    def _renumber(self):
        pass  # row numbers not needed for scraper config

    def _recolor(self):
        for i, row in enumerate(self._entries):
            bg = self._get_row_bg(row)
            row["frame"].config(bg=bg)

    # ------------------------------------------------------------------
    # Scroll helpers
    # ------------------------------------------------------------------
    def _on_scroll(self, event):
        if event.delta:
            units = -1 * (event.delta // 120)
        elif event.num == 4:
            units = -1
        elif event.num == 5:
            units = 1
        else:
            return
        # Clamp scroll to prevent overscrolling past the top or bottom
        first, last = self._canvas.yview()
        if units < 0 and first <= 0:
            return  # Already at top
        if units > 0 and last >= 1:
            return  # Already at bottom
        self._canvas.yview_scroll(units, "units")

    def _bind_scroll_recursive(self, widget):
        """Bind MouseWheel on widget and all its descendants."""
        widget.bind("<MouseWheel>", self._on_scroll)
        widget.bind("<Button-4>", self._on_scroll)
        widget.bind("<Button-5>", self._on_scroll)
        for child in widget.winfo_children():
            self._bind_scroll_recursive(child)

    # ------------------------------------------------------------------
    # Auto-resize window to content
    # ------------------------------------------------------------------
    def _auto_resize(self):
        self.update_idletasks()
        max_h = int(self.winfo_screenheight() * self._MAX_H_FRAC)
        if self._chrome_h is None:
            self._chrome_h = self.winfo_reqheight() - self._canvas.winfo_reqheight()
        avail_content = max(max_h - self._chrome_h, 50)
        content_h = min(self._rf.winfo_reqheight(), avail_content)
        self._canvas.configure(height=content_h)
        w = max(self.winfo_reqwidth(), self._rf.winfo_reqwidth() + 60)
        w = min(w, int(self.winfo_screenwidth() * 0.95))
        h = self._chrome_h + content_h
        h = max(h, 320)
        if self._on_resize:
            self._on_resize(w, h)

    # ------------------------------------------------------------------
    # Carga de config.txt
    # ------------------------------------------------------------------
    def _load_config(self):
        scraper = _import_scraper()
        try:
            retencion, tablas = scraper.leer_configuracion()
        except FileNotFoundError:
            self._ret_var.set("6")
            self._entries = []
            return
        except OSError as e:
            messagebox.showerror("Error", f"No se pudo leer config.txt:\n{e}", parent=self)
            return
        self._ret_var.set(str(retencion))
        self._entries = []
        for t in tablas:
            self._add_row(name_val=t["name"], url_val=t["url"])

    # ------------------------------------------------------------------
    # Ejecutar scraper
    # ------------------------------------------------------------------
    def _run_scraper(self):
        scraper = _import_scraper()
        win = tk.Toplevel(self)
        win.title("Actualizando tablas...")
        win.configure(bg=BG)
        win.grab_set()
        tk.Label(win, text="Conectando con el servidor...",
                 font=FONT_NORMAL, bg=BG, fg=FG_DARK, wraplength=360).pack(pady=(40, 16))
        bar = ttk.Progressbar(win, mode="indeterminate", length=300)
        bar.pack(padx=50)
        bar.start(12)
        win.update_idletasks()
        w = max(win.winfo_reqwidth(), 400)
        h = win.winfo_reqheight()
        win.resizable(False, False)
        _center(win, w, h)

        def run():
            try:
                scraper.run_scrape()
                win.after(0, lambda: _done(True, None))
            except Exception as exc:  # noqa: BLE001
                win.after(0, lambda e=exc: _done(False, e))

        def _done(ok, exc):
            bar.stop()
            win.destroy()
            if ok:
                messagebox.showinfo("Listo", "Tablas actualizadas correctamente.", parent=self)
            else:
                messagebox.showerror("Error",
                                     f"No se pudieron actualizar las tablas:\n{exc}", parent=self)

        threading.Thread(target=run, daemon=True).start()


# ===========================================================================
# MAIN WINDOW
# ===========================================================================

class MainWindow(tk.Tk):
    """Single-window view controller.

    All views (menu, data editor, tabla/percent options) swap into this one root
    window — no separate toplevels. Closing the window cleans up input.txt.
    """

    def __init__(self):
        super().__init__()
        # Apply DPI scaling to fonts and widget dimensions before any UI is built.
        if _DPI_SCALE != 1.0:
            self.tk.call("tk", "scaling", _DPI_SCALE)
        self.title("FOX")
        self.configure(bg=BG)
        self._rows = None
        self._mode = "tabla"
        self._view = None
        self.protocol("WM_DELETE_WINDOW", self._cleanup_and_exit)
        self._show_menu()

    # ------------------------------------------------------------------
    # View management
    # ------------------------------------------------------------------

    def _set_view(self, frame):
        """Tear down the current view, pack the new one, then fit it to content."""
        if self._view is not None:
            self._view.destroy()
        self._view = frame
        frame.pack(fill="both", expand=True)
        frame.fit()
        self.update_idletasks()
        # Route Escape (back/cancel) from anywhere inside this view.
        self.unbind_all("<Escape>")
        if hasattr(frame, "_escape"):
            self.bind_all("<Escape>", lambda e: frame._escape())
        self.update_idletasks()

    # ------------------------------------------------------------------
    # Views
    # ------------------------------------------------------------------

    def _show_menu(self):
        self.title("FOX")
        self.resizable(False, False)
        self.unbind_all("<Escape>")
        if self._view is not None:
            self._view.destroy()

        f = tk.Frame(self, bg=BG)
        self._view = f
        f.pack(fill="both", expand=True)

        tk.Label(f, text="FOX", font=FONT_TITLE,
                 bg=BG, fg=ACCENT).pack(pady=(SPACING_L, SPACING_XS))
        tk.Label(f, text="Actualizador de valores",
                 font=FONT_NORMAL, bg=BG, fg=MUTED).pack(pady=(0, SPACING_L))

        bf = tk.Frame(f, bg=BG)
        bf.pack(fill="x", padx=SPACING_L)
        bf.columnconfigure(0, weight=1)
        for i, (label, cmd, color) in enumerate([
            ("Tablas",                      lambda: self._start_flow("tabla"),      ACCENT),
            ("Porcentaje",                  lambda: self._start_flow("porcentaje"), ACCENT),
            ("Actualizar tablas (scraper)", self._run_scraper,                      BTN_NEUTRAL),
        ]):
            _styled_btn(bf, label, cmd, color, width=0).grid(
                row=i, column=0, sticky="ew", pady=SPACING_S)

        tk.Label(f, text="", bg=BG).pack(expand=True)
        ver_frame = tk.Frame(f, bg=BG)
        ver_frame.pack(pady=(0, SPACING_S))
        tk.Label(ver_frame, text=f"v{_app_version()}", font=FONT_SMALL, bg=BG, fg=MUTED).pack(side="left")
        update_btn = UpdateCheckButton(ver_frame, current_version=_app_version())
        update_btn.pack(side="left", padx=(SPACING_XS, 0))
        update_btn.check()

        self.update_idletasks()
        w = max(self.winfo_reqwidth(), 440)
        h = self.winfo_reqheight()
        # Clamp to 95% of screen bounds so the window fits on small screens.
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = min(w, int(sw * 0.95))
        h = min(h, int(sh * 0.95))
        w = max(w, 420)
        h = max(h, 320)
        _center(self, w, h)

    def _start_flow(self, mode):
        """Begin the Tablas or Porcentaje flow — seed the editor, then swap."""
        self._mode = mode
        initial = _fox().read_input_file() or []
        self._show_editor(initial)

    def _show_editor(self, initial):
        ed = DataEditor(
            self, initial,
            on_continue=self._editor_continue,
            on_cancel=self._show_menu,
            on_resize=lambda w, h: _center(self, w, h),
        )
        self.title("FOX — Datos a calcular")
        self.resizable(True, True)
        self._set_view(ed)

    def _editor_continue(self, rows):
        self._rows = rows
        if self._mode == "porcentaje":
            self._show_percent_options()
        else:
            self._show_tabla_options()

    def _back_to_editor(self):
        self._show_editor(self._rows)

    def _show_tabla_options(self):
        op = TablaOptions(
            self, self._rows,
            on_back=self._back_to_editor,
            on_done=self._generate_done,
            on_resize=lambda w, h: _center(self, w, h),
        )
        self.title("FOX — Configuración de tabla")
        self.resizable(False, False)
        self._set_view(op)

    def _show_percent_options(self):
        op = PercentOptions(
            self, self._rows,
            on_back=self._back_to_editor,
            on_done=self._generate_done,
            on_resize=lambda w, h: _center(self, w, h),
        )
        self.title("FOX — Configuración porcentual")
        self.resizable(False, False)
        self._set_view(op)

    def _generate_done(self):
        """Fully reset to a fresh menu after a PDF has been generated."""
        # Delete crash-recovery file after successful output
        try:
            inp = os.path.join(_fox().BASE_PATH, "input.txt")
            if os.path.exists(inp):
                os.remove(inp)
        except OSError:
            pass
        self._rows = None
        self._show_menu()

    def _cleanup_and_exit(self):
        self.destroy()

    def _run_scraper(self):
        """Open the scraper configuration view (edit TABLAS/config.txt + run scraper)."""
        # Primera ejecución: pedir credenciales de agendae.com.ar si faltan
        if not _ensure_agendae_cfg(self):
            return  # El usuario canceló; no abrimos la vista del scraper
        sc = ScraperConfig(
            self,
            on_back=self._show_menu,
            on_done=self._show_menu,
            on_resize=lambda w, h: _center(self, w, h),
        )
        self.title("FOX — Configuración del scraper")
        self.resizable(False, False)
        self._set_view(sc)


# ===========================================================================
# ENTRY POINT
# ===========================================================================

def run_app():
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    run_app()