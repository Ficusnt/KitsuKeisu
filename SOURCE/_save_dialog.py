import os
import tkinter as tk

# Constants/Styles — imported from the design system instead of duplicated
from theme import (
    ACCENT,
    BG,
    BTN_PADX,
    BTN_PADY,
    FG_DARK,
    FG_LIGHT,
    FONT_BOLD,
    FONT_NORMAL,
    MUTED,
    SPACING_L,
    SPACING_S,
    SPACING_XS,
)


class SavePDFDialog(tk.Frame):
    def __init__(self, parent, suggested_name="", on_ok=None, on_back=None):
        super().__init__(parent, bg=BG)
        self.on_ok = on_ok
        self.on_back = on_back

        # Pre-fill logic
        admin, edif, unid = "", "", ""
        if suggested_name:
            # Ensure we only use the filename, not the full path
            filename = os.path.basename(suggested_name)
            # Strip .pdf and any (tabla) / (porcentaje) suffix so they
            # don't get duplicated when regenerating.
            base = filename.replace(".pdf", "")
            for suffix in (" (tabla)", " (porcentaje)"):
                if base.endswith(suffix):
                    base = base[: -len(suffix)]
                    break
            # Split on the " - " separator used in generated filenames.
            parts = base.split(" - ", 2)
            if len(parts) >= 1:
                admin = parts[0]
            if len(parts) >= 2:
                edif = parts[1]
            if len(parts) >= 3:
                unid = parts[2]

        container = tk.Frame(self, bg=BG, padx=SPACING_L, pady=SPACING_L)
        container.pack(fill="both", expand=True)

        fields = [
            ("Administracion:", admin),
            ("Edificio/Calle:", edif),
            ("Unidad:", unid)
        ]

        self.vars = []
        for label_text, default_val in fields:
            row = tk.Frame(container, bg=BG)
            row.pack(fill="x", pady=SPACING_XS)
            tk.Label(row, text=label_text, font=FONT_NORMAL, bg=BG, fg=FG_DARK, width=15, anchor="w").pack(side="left")
            var = tk.StringVar(value=default_val)
            tk.Entry(row, textvariable=var, font=FONT_NORMAL, width=28, relief="solid", bd=1).pack(side="left", padx=SPACING_S)
            self.vars.append(var)

        btn_frame = tk.Frame(container, bg=BG)
        btn_frame.pack()

        if self.on_back:
            back_btn = tk.Button(btn_frame, text="Volver", command=self._on_back,
                                bg=MUTED, fg=FG_LIGHT, font=FONT_NORMAL,
                                relief="flat", padx=BTN_PADX, pady=BTN_PADY, cursor="hand2")
            back_btn.pack(side="left", padx=(0, SPACING_S))

        btn = tk.Button(btn_frame, text="Generar PDF", command=self._on_ok,
                        bg=ACCENT, fg=FG_LIGHT, font=FONT_BOLD,
                        relief="flat", padx=BTN_PADX, pady=BTN_PADY, cursor="hand2")
        btn.pack(side="left")

    def _on_ok(self):
        data = [v.get().strip() for v in self.vars]
        if self.on_ok:
            self.on_ok(data)

    def _on_back(self):
        if self.on_back:
            self.destroy()
            self.on_back()
