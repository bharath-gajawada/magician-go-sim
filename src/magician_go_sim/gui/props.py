"""Properties panel: edit the selected item (or the floor) with exact numbers."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ..core.layout import COLORS, SHAPES, SIGN_NAMES

F, I, S = "float", "int", "str"
XY = [("x (cm)", "x", F), ("y (cm)", "y", F)]
SPEC = {
    "wall": [("centre x (cm)", "cx", F), ("centre y (cm)", "cy", F), ("width (cm)", "w", F),
             ("height (cm)", "h", F), ("angle (deg)", "angle", F)],
    "waypoint": XY,
    "object": XY + [("colour", "color", COLORS), ("shape", "shape", SHAPES)],
    "tag": XY + [("tag id", "tag_id", I)],
    "sign": XY + [("name", "name", SIGN_NAMES), ("facing (deg)", "angle", F)],
    "start": XY + [("heading (deg)", "yaw", F)],
    "linept": XY,
}
TITLES = {"wall": "Wall", "waypoint": "Waypoint", "object": "Camera object", "tag": "Tag", "sign": "Sign",
          "start": "Start pose", "linept": "Line point"}


class PropertiesPanel(ttk.LabelFrame):
    def __init__(self, master, app):
        super().__init__(master, text="Properties", padding=6)
        self.app = app
        self._vars = {}
        self._widgets = {}
        self._kind = None
        self.show(None)

    def _clear(self):
        for w in self.winfo_children():
            w.destroy()
        self._vars.clear()
        self._widgets.clear()

    def show(self, sel):
        self._clear()
        self._kind = sel[0] if sel else None
        if not sel:
            self.config(text="Floor")
            spec = [("name", "name", S), ("width (cm)", "width", F), ("height (cm)", "height", F)]
            values = {"name": self.app.layout.name, "width": self.app.layout.width,
                      "height": self.app.layout.height}
        else:
            self.config(text=TITLES.get(sel[0], "Properties"))
            spec = SPEC[sel[0]]
            values = self.app.item_values(sel)
        for r, (label, key, typ) in enumerate(spec):
            ttk.Label(self, text=label).grid(row=r, column=0, sticky=tk.W, pady=1)
            var = tk.StringVar(value=self._fmt(values.get(key), typ))
            self._vars[key] = (var, typ)
            if isinstance(typ, list):
                w = ttk.Combobox(self, textvariable=var, values=typ, width=9, state="readonly")
                w.bind("<<ComboboxSelected>>", lambda e: self.commit())
            else:
                w = ttk.Entry(self, textvariable=var, width=10)
                w.bind("<Return>", lambda e: self.commit())
                w.bind("<FocusOut>", lambda e: self.commit())
            w.grid(row=r, column=1, sticky=tk.EW, padx=(6, 0), pady=1)
            self._widgets[key] = w
        self.columnconfigure(1, weight=1)
        if sel:
            hint = {"wall": "Drag the corner squares to resize, the round knob to rotate (Shift = 15° steps)."}.get(
                sel[0], "Drag on the floor, or type exact values here.")
            ttk.Label(self, text=hint, wraplength=170, foreground="#5B6773").grid(
                row=len(spec), column=0, columnspan=2, sticky=tk.W, pady=(6, 0))

    @staticmethod
    def _fmt(v, typ):
        if v is None:
            return ""
        if typ == F:
            return f"{float(v):.1f}".rstrip("0").rstrip(".")
        return str(v)

    def refresh(self):
        """Update shown numbers while dragging, without rebuilding the form."""
        sel = self.app.sel
        if (sel[0] if sel else None) != self._kind or not sel:
            return
        values = self.app.item_values(sel)
        focus = self.focus_get()
        for key, (var, typ) in self._vars.items():
            if key in values and focus is not self._widgets.get(key):
                var.set(self._fmt(values[key], typ))

    def commit(self):
        sel = self.app.sel
        try:
            vals = {}
            for key, (var, typ) in self._vars.items():
                raw = var.get().strip()
                vals[key] = float(raw) if typ == F else int(float(raw)) if typ == I else raw
        except ValueError:
            return
        if not sel:
            self.app.apply_floor(vals["name"], vals["width"], vals["height"])
        else:
            self.app.set_item_values(sel, vals)

    def focus_first(self):
        for w in self.winfo_children():
            if isinstance(w, ttk.Entry):
                w.focus_set()
                w.select_range(0, tk.END)
                break
