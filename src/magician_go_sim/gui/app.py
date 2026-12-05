"""Simulator window: layout builder + live simulation + script runner."""
from __future__ import annotations

import copy
import os
import queue
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from typing import Optional

from .. import __version__, templates
from ..core.engine import Engine
from ..core.layout import COLORS, SHAPES, SIGN_NAMES, Background, Layout, Marker, Wall
from ..core.profile import Profile
from ..runtime.runner import ScriptRunner
from ..runtime.scripts import find_file, layout_for_script, layout_ref
from . import theme as C
from .canvas import Image, SimCanvas
from .history import History
from .props import PropertiesPanel

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

TOOLS = [("select", "Select / move", "V"), ("wall", "Wall (drag)", "W"), ("start", "Start pose", "S"),
         ("waypoint", "Waypoint", "P"), ("line", "Line track", "L"), ("object", "Camera object", "O"),
         ("tag", "Tag", "T"), ("sign", "Sign", "G"), ("erase", "Erase", "E")]
HINTS = {
    "select": "Click an item to select it. Drag to move; drag the squares/knob on a selected wall to resize/rotate.",
    "wall": "Drag on the floor to draw a wall. Resize or rotate it afterwards with the Select tool.",
    "start": "Click to place the start pose, drag to aim the robot. (0, 0, 0) of the odometer is this pose.",
    "waypoint": "Click to drop numbered waypoints; they turn amber when the robot reaches them.",
    "line": "Click to add points of the black line track (closed loops are followed round and round).",
    "object": "Click to place a coloured block/prop for the cameras (colour and shape on the left).",
    "tag": "Click to place a numbered tag for the arm camera.",
    "sign": "Click to place a guide sign for beta_go.car_camera_is_detected(name).",
    "erase": "Click an item to delete it.",
}
SHORTCUTS = """Tools:  V select   W wall   S start   P waypoint   L line   O object   T tag   G sign   E erase
Edit:   Ctrl+Z undo   Ctrl+Y / Ctrl+Shift+Z redo   Ctrl+D duplicate   Delete remove
        arrow keys nudge (Shift = 10 cm)   R / Shift+R rotate 15 deg   Esc deselect
File:   Ctrl+N new   Ctrl+O open layout   Ctrl+S save layout   Ctrl+Shift+S save as
View:   F fit view   + / - zoom   mouse wheel zoom   right/middle drag pan
Run:    F5 run   F6 pause/resume   F7 stop   F8 reset robot
Mouse:  right-click an item for a menu; double-click an item to edit its numbers"""


class App:
    def __init__(self, root: tk.Tk, layout_path=None, script_path=None, profile_path=None, api_path=None):
        self.root = root
        self.api_path = api_path
        self.layout = Layout.load(layout_path) if layout_path else templates.build("blank")
        self.layout_file: Optional[str] = layout_path
        self.script_file: Optional[str] = None
        self.profile_file: Optional[str] = profile_path
        self.profile = Profile.load(profile_path) if profile_path else self._default_profile()
        self.history = History()
        self.dirty = False
        self.sel = None
        self.engine = Engine(self.layout, self.profile, realtime=True)
        self.out_q: "queue.Queue[str]" = queue.Queue()
        self.runner = ScriptRunner(self.engine, api_path, self.out_q.put)
        self.log_shown = self.engine.event_count

        self.tool = tk.StringVar(value="select")
        self.snap_var = tk.StringVar(value="5")
        self.obj_color = tk.StringVar(value="red")
        self.obj_shape = tk.StringVar(value="cube")
        self.tag_id = tk.IntVar(value=1)
        self.sign_name = tk.StringVar(value="stop")
        self.show_rays = tk.BooleanVar(value=True)
        self.show_fov = tk.BooleanVar(value=False)
        self.show_trail = tk.BooleanVar(value=True)
        self.show_grid = tk.BooleanVar(value=True)
        self.log_reads = tk.BooleanVar(value=False)
        self.stop_on_hit = tk.BooleanVar(value=False)
        self.reset_before = tk.BooleanVar(value=True)
        self.noise = tk.BooleanVar(value=self.profile.sensor_noise)
        self.safety = tk.BooleanVar(value=self.profile.safety_switch)
        self.speed_var = tk.StringVar(value="1x")

        root.geometry("1500x920")
        root.minsize(1100, 680)
        self._build()
        self._update_title()
        if script_path:
            self.load_script(script_path)
        else:
            self._load_default_script()
        self._after_id = root.after(60, self._tick)
        root.protocol("WM_DELETE_WINDOW", self.quit)

    @staticmethod
    def _default_profile() -> Profile:
        p = os.path.join(REPO, "profiles", "default.json")
        return Profile.load(p) if os.path.exists(p) else Profile()

    # ================================================================ build
    def _build(self):
        r = self.root
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Run.TButton", font=("TkDefaultFont", 10, "bold"))
        style.configure("Tool.Toolbutton", padding=(8, 4), anchor="w")
        self._build_menu()

        bar = ttk.Frame(r, padding=(8, 5))
        bar.pack(side=tk.TOP, fill=tk.X)
        self.undo_btn = ttk.Button(bar, text="Undo", width=6, command=self.undo)
        self.undo_btn.pack(side=tk.LEFT)
        self.redo_btn = ttk.Button(bar, text="Redo", width=6, command=self.redo)
        self.redo_btn.pack(side=tk.LEFT, padx=4)
        ttk.Separator(bar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)
        ttk.Label(bar, text="Snap").pack(side=tk.LEFT)
        ttk.Combobox(bar, textvariable=self.snap_var, values=["Off", "1", "5", "10", "25"], width=4,
                     state="readonly").pack(side=tk.LEFT, padx=(4, 0))
        ttk.Label(bar, text="cm").pack(side=tk.LEFT, padx=(2, 8))
        ttk.Button(bar, text="Fit view", command=lambda: self.canvas.fit_view()).pack(side=tk.LEFT)
        ttk.Checkbutton(bar, text="Grid", variable=self.show_grid).pack(side=tk.LEFT, padx=(12, 0))
        ttk.Checkbutton(bar, text="Ultrasonic beams", variable=self.show_rays).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Checkbutton(bar, text="Camera view", variable=self.show_fov).pack(side=tk.LEFT, padx=(8, 0))
        ttk.Checkbutton(bar, text="Trail", variable=self.show_trail).pack(side=tk.LEFT, padx=(8, 0))
        self.api_lbl = ttk.Label(bar, text="")
        self.api_lbl.pack(side=tk.RIGHT)

        self.status = tk.StringVar(value=HINTS["select"])
        ttk.Label(r, textvariable=self.status, relief=tk.SUNKEN, anchor=tk.W, padding=(8, 2)).pack(
            side=tk.BOTTOM, fill=tk.X)

        body = ttk.Frame(r)
        body.pack(fill=tk.BOTH, expand=True)
        left = ttk.Frame(body, padding=8, width=222)
        left.pack(side=tk.LEFT, fill=tk.Y)
        left.pack_propagate(False)
        right = ttk.Frame(body, padding=8, width=480)
        right.pack(side=tk.RIGHT, fill=tk.Y)
        right.pack_propagate(False)
        mid = ttk.Frame(body)
        mid.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # ---- left: tools, item options, properties
        ttk.Label(left, text="Layout tools", font=("TkDefaultFont", 10, "bold")).pack(anchor=tk.W)
        for key, text, hot in TOOLS:
            ttk.Radiobutton(left, text=f"{text}   [{hot}]", value=key, variable=self.tool, style="Tool.Toolbutton",
                            command=self._tool_changed).pack(fill=tk.X, pady=1)
        opts = ttk.LabelFrame(left, text="Next item", padding=6)
        opts.pack(fill=tk.X, pady=(8, 0))
        ttk.Label(opts, text="Object colour").grid(row=0, column=0, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.obj_color, values=COLORS, width=8, state="readonly").grid(row=0, column=1)
        ttk.Label(opts, text="Object shape").grid(row=1, column=0, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.obj_shape, values=SHAPES, width=8, state="readonly").grid(row=1, column=1)
        ttk.Label(opts, text="Sign name").grid(row=2, column=0, sticky=tk.W)
        ttk.Combobox(opts, textvariable=self.sign_name, values=SIGN_NAMES, width=8, state="readonly").grid(row=2, column=1)
        ttk.Label(opts, text="Next tag id").grid(row=3, column=0, sticky=tk.W)
        ttk.Spinbox(opts, from_=0, to=999, textvariable=self.tag_id, width=8).grid(row=3, column=1, pady=1)
        line_row = ttk.Frame(left)
        line_row.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(line_row, text="Close line loop", command=self.close_line).pack(side=tk.LEFT, expand=True, fill=tk.X)
        ttk.Button(line_row, text="Clear line", command=self.clear_line).pack(side=tk.LEFT, expand=True, fill=tk.X,
                                                                              padx=(4, 0))
        self.props = PropertiesPanel(left, self)
        self.props.pack(fill=tk.X, pady=(8, 0))

        # ---- centre: canvas
        self.canvas = SimCanvas(mid, self)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # ---- right: run panel
        run = ttk.Frame(right)
        run.pack(fill=tk.X)
        self.run_btn = ttk.Button(run, text="Run (F5)", style="Run.TButton", command=self.run_script)
        self.run_btn.pack(side=tk.LEFT)
        self.pause_btn = ttk.Button(run, text="Pause", command=self.toggle_pause)
        self.pause_btn.pack(side=tk.LEFT, padx=4)
        ttk.Button(run, text="Stop", command=self.stop_script).pack(side=tk.LEFT)
        ttk.Button(run, text="Reset", command=self.reset_robot).pack(side=tk.LEFT, padx=4)
        sp = ttk.Combobox(run, textvariable=self.speed_var, values=["0.5x", "1x", "2x", "5x", "10x", "25x"],
                          width=5, state="readonly")
        sp.pack(side=tk.RIGHT)
        sp.bind("<<ComboboxSelected>>", lambda e: setattr(self.engine, "speed", float(self.speed_var.get()[:-1])))
        ttk.Label(run, text="Speed").pack(side=tk.RIGHT, padx=4)

        hdr = ttk.Frame(right)
        hdr.pack(fill=tk.X, pady=(8, 2))
        self.script_lbl = ttk.Label(hdr, text="Script (DobotLab Python Lab code)")
        self.script_lbl.pack(side=tk.LEFT)
        ttk.Button(hdr, text="Save…", command=self.save_script).pack(side=tk.RIGHT)
        ttk.Button(hdr, text="Open…", command=self.open_script).pack(side=tk.RIGHT, padx=4)
        self.editor = tk.Text(right, height=12, width=10, wrap=tk.NONE, font=("TkFixedFont", 10), undo=True,
                              background="#FFFFFF", foreground=C.INK, insertbackground=C.INK)
        self.editor.pack(fill=tk.BOTH, expand=True)

        opt = ttk.LabelFrame(right, text="Simulation options", padding=6)
        opt.pack(fill=tk.X, pady=(8, 0))
        ttk.Checkbutton(opt, text="Safety switch (stop near obstacles)", variable=self.safety,
                        command=self._flags_changed).grid(row=0, column=0, columnspan=2, sticky=tk.W)
        ttk.Checkbutton(opt, text="Stop script on collision", variable=self.stop_on_hit,
                        command=self._flags_changed).grid(row=1, column=0, sticky=tk.W)
        ttk.Checkbutton(opt, text="Sensor noise", variable=self.noise, command=self._flags_changed).grid(
            row=1, column=1, sticky=tk.W, padx=(12, 0))
        ttk.Checkbutton(opt, text="Reset pose before run", variable=self.reset_before).grid(row=2, column=0, sticky=tk.W)
        ttk.Checkbutton(opt, text="Log sensor reads", variable=self.log_reads).grid(row=2, column=1, sticky=tk.W,
                                                                                    padx=(12, 0))

        ttk.Label(right, text="Robot state").pack(anchor=tk.W, pady=(8, 2))
        self.readout = tk.Text(right, height=11, width=10, state=tk.DISABLED, font=("TkFixedFont", 10),
                               background=C.FLOOR, foreground=C.INK, relief=tk.FLAT)
        self.readout.pack(fill=tk.X)
        lbar = ttk.Frame(right)
        lbar.pack(fill=tk.X, pady=(8, 2))
        ttk.Label(lbar, text="Console and command log").pack(side=tk.LEFT)
        ttk.Button(lbar, text="Clear", command=self.clear_log).pack(side=tk.RIGHT)
        self.log = tk.Text(right, height=9, width=10, state=tk.DISABLED, font=("TkFixedFont", 9), wrap=tk.WORD,
                           background="#FFFFFF", foreground=C.INK)
        self.log.pack(fill=tk.BOTH, expand=True)
        self.log.tag_configure("warn", foreground="#C92A2A")
        self.log.tag_configure("script", foreground="#1864AB")
        self._bind_keys()
        self._update_api_label()

    def _build_menu(self):
        r = self.root
        m = tk.Menu(r)
        f = tk.Menu(m, tearoff=0)
        f.add_command(label="New blank layout", accelerator="Ctrl+N", command=lambda: self.new_from_template("blank"))
        tm = tk.Menu(f, tearoff=0)
        for n in templates.names():
            tm.add_command(label=f"{n.replace('_', ' ').title()}  -  {templates.TEMPLATES[n][0]}",
                           command=lambda n=n: self.new_from_template(n))
        f.add_cascade(label="New from template", menu=tm)
        f.add_command(label="Open layout…", accelerator="Ctrl+O", command=self.open_layout)
        f.add_command(label="Save layout", accelerator="Ctrl+S", command=self.save_layout)
        f.add_command(label="Save layout as…", accelerator="Ctrl+Shift+S", command=lambda: self.save_layout(True))
        f.add_separator()
        f.add_command(label="Set background image…", command=self.set_background)
        f.add_command(label="Background settings…", command=self.background_settings)
        f.add_command(label="Remove background", command=self.remove_background)
        f.add_separator()
        f.add_command(label="Quit", command=self.quit)
        m.add_cascade(label="File", menu=f)

        e = tk.Menu(m, tearoff=0)
        e.add_command(label="Undo", accelerator="Ctrl+Z", command=self.undo)
        e.add_command(label="Redo", accelerator="Ctrl+Y", command=self.redo)
        e.add_separator()
        e.add_command(label="Duplicate", accelerator="Ctrl+D", command=self.duplicate)
        e.add_command(label="Rotate +15°", accelerator="R", command=lambda: self.rotate_sel(15))
        e.add_command(label="Delete", accelerator="Del", command=self.delete_selected)
        m.add_cascade(label="Edit", menu=e)

        s = tk.Menu(m, tearoff=0)
        s.add_command(label="Open script…", command=self.open_script)
        s.add_command(label="Save script…", command=self.save_script)
        s.add_separator()
        for title, folder, prefix in (("Validation scripts (run on the real robot too)", "validation", "V"),
                                      ("Examples", "examples", "")):
            sub = tk.Menu(s, tearoff=0)
            d = os.path.join(REPO, folder)
            files = sorted(x for x in os.listdir(d) if x.endswith(".py") and x.startswith(prefix)) if os.path.isdir(d) else []
            for fn in files:
                sub.add_command(label=fn, command=lambda p=os.path.join(d, fn): self.load_script(p))
            s.add_cascade(label=title, menu=sub)
        m.add_cascade(label="Script", menu=s)

        rr = tk.Menu(m, tearoff=0)
        rr.add_command(label="Run", accelerator="F5", command=self.run_script)
        rr.add_command(label="Pause / resume", accelerator="F6", command=self.toggle_pause)
        rr.add_command(label="Stop", accelerator="F7", command=self.stop_script)
        rr.add_command(label="Reset robot", accelerator="F8", command=self.reset_robot)
        rr.add_separator()
        rr.add_command(label="Load robot profile…", command=self.load_profile)
        rr.add_command(label="Save robot profile as…", command=self.save_profile)
        rr.add_command(label="Reset robot profile to defaults", command=self.default_profile_cmd)
        m.add_cascade(label="Robot", menu=rr)

        h = tk.Menu(m, tearoff=0)
        h.add_command(label="Keyboard shortcuts", command=lambda: messagebox.showinfo("Shortcuts", SHORTCUTS))
        h.add_command(label="About", command=lambda: messagebox.showinfo(
            "About", f"Magician Go simulator {__version__}\nRuns DobotLab Python Lab scripts in a virtual arena.\n"
                     "See README.md and docs/ in the repository."))
        m.add_cascade(label="Help", menu=h)
        r.config(menu=m)
        self.ctx = tk.Menu(r, tearoff=0)
        self.ctx.add_command(label="Properties", command=self.focus_props)
        self.ctx.add_command(label="Duplicate", command=self.duplicate)
        self.ctx.add_command(label="Rotate +90°", command=lambda: self.rotate_sel(90))
        self.ctx.add_separator()
        self.ctx.add_command(label="Delete", command=self.delete_selected)

    def _bind_keys(self):
        r = self.root
        r.bind_all("<Key>", self._on_key)
        for seq, fn in (("<Control-z>", self.undo), ("<Control-y>", self.redo), ("<Control-Z>", self.redo),
                        ("<Control-d>", self.duplicate), ("<Control-s>", self.save_layout),
                        ("<Control-S>", lambda: self.save_layout(True)), ("<Control-o>", self.open_layout),
                        ("<Control-n>", lambda: self.new_from_template("blank"))):
            r.bind_all(seq, lambda e, fn=fn: self._guard(e) and fn())
        for seq, fn in (("<F5>", self.run_script), ("<F6>", self.toggle_pause), ("<F7>", self.stop_script),
                        ("<F8>", self.reset_robot)):
            r.bind_all(seq, lambda e, fn=fn: fn())

    @staticmethod
    def _typing(widget) -> bool:
        return widget.winfo_class() in ("Text", "Entry", "TEntry", "TCombobox", "TSpinbox", "Spinbox")

    def _guard(self, e) -> bool:
        return not self._typing(e.widget)

    def _on_key(self, e):
        if self._typing(e.widget) or (e.state & 0x4):          # ignore while typing / Ctrl combos
            return
        k = e.keysym
        lower = k.lower()
        for key, _, hot in TOOLS:
            if lower == hot.lower() and len(k) == 1:
                self.tool.set(key)
                self._tool_changed()
                return
        if k in ("Delete", "BackSpace"):
            self.delete_selected()
        elif lower == "f":
            self.canvas.fit_view()
        elif lower == "r":
            self.rotate_sel(-15 if (e.state & 0x1) else 15)
        elif k == "Escape":
            self.select(None)
            self.canvas.draft = None
        elif k in ("plus", "equal"):
            self.canvas.zoom(1.2)
        elif k in ("minus", "underscore"):
            self.canvas.zoom(1 / 1.2)
        elif k in ("Left", "Right", "Up", "Down"):
            step = 10.0 if (e.state & 0x1) else (self.snap_cm() or 1.0)
            self.nudge({"Left": (-step, 0), "Right": (step, 0), "Up": (0, step), "Down": (0, -step)}[k])

    # ============================================================ helpers
    def snap_cm(self) -> float:
        v = self.snap_var.get()
        return 0.0 if v == "Off" else float(v)

    def editable(self, quiet: bool = False) -> bool:
        if self.runner.running:
            if not quiet:
                self.status.set("Stop the script before editing the layout")
            return False
        return True

    def runner_busy(self) -> bool:
        return self.runner.running

    def _tool_changed(self):
        self.canvas.draft = None
        self.status.set(HINTS[self.tool.get()])
        self.canvas.config(cursor="arrow" if self.tool.get() == "select" else "crosshair")

    def cursor_moved(self, x, y):
        self.status.set(f"x {x:7.1f} cm   y {y:7.1f} cm      {HINTS[self.tool.get()]}")

    def _lists(self):
        L = self.layout
        return {"waypoint": L.waypoints, "object": L.objects, "tag": L.tags, "sign": L.signs}

    def marker(self, kind, i) -> Marker:
        return self._lists()[kind][i]

    def position_of(self, sel):
        kind, i = sel
        L = self.layout
        if kind == "wall":
            return (L.walls[i].cx, L.walls[i].cy)
        if kind == "start":
            return (L.start[0], L.start[1])
        if kind == "linept":
            return tuple(L.line[i])
        m = self.marker(kind, i)
        return (m.x, m.y)

    def item_values(self, sel) -> dict:
        kind, i = sel
        L = self.layout
        if kind == "wall":
            w = L.walls[i]
            return {"cx": w.cx, "cy": w.cy, "w": w.w, "h": w.h, "angle": w.angle}
        if kind == "start":
            return {"x": L.start[0], "y": L.start[1], "yaw": L.start[2]}
        if kind == "linept":
            return {"x": L.line[i][0], "y": L.line[i][1]}
        m = self.marker(kind, i)
        return {"x": m.x, "y": m.y, "color": m.color, "shape": m.shape, "tag_id": m.tag_id, "name": m.name,
                "angle": m.angle}

    def set_item_values(self, sel, v: dict):
        if not self.editable():
            return
        kind, i = sel
        L = self.layout
        if self.item_values(sel) == {**self.item_values(sel), **v}:
            return
        self.checkpoint()
        if kind == "wall":
            w = L.walls[i]
            w.cx, w.cy, w.angle = v["cx"], v["cy"], v["angle"]
            w.w, w.h = max(1.0, v["w"]), max(1.0, v["h"])
        elif kind == "start":
            L.start = (v["x"], v["y"], v["yaw"])
        elif kind == "linept":
            L.line[i] = (v["x"], v["y"])
        else:
            m = self.marker(kind, i)
            for k, val in v.items():
                setattr(m, k, val)
        self.layout_changed(refresh_props=True)

    # ------------------------------------------------------- state changes
    def checkpoint(self):
        if self.history.checkpoint(self.layout):
            self.dirty = True

    def layout_changed(self, refresh_props: bool = False):
        self.dirty = True
        self.engine.reset(self.layout, quiet=True)
        if refresh_props:
            self.props.refresh()
        else:
            self.props.show(self.sel)
        self._update_title()

    def select(self, sel):
        self.sel = sel
        self.props.show(sel)

    def focus_props(self):
        self.props.focus_first()

    def popup_menu(self, x, y):
        self.ctx.tk_popup(x, y)

    def delete(self, sel):
        kind, i = sel
        L = self.layout
        lists = {**self._lists(), "wall": L.walls, "linept": L.line}
        if kind in lists and i < len(lists[kind]):
            lists[kind].pop(i)
        self.sel = None
        self.layout_changed()

    def delete_selected(self):
        if self.sel and self.sel[0] != "start" and self.editable():
            self.checkpoint()
            self.delete(self.sel)

    def duplicate(self):
        if not self.sel or not self.editable() or self.sel[0] == "start":
            return
        kind, i = self.sel
        self.checkpoint()
        L = self.layout
        off = max(self.snap_cm(), 8.0)
        if kind == "wall":
            w = copy.copy(L.walls[i]); w.cx += off; w.cy += off
            L.walls.append(w); self.sel = ("wall", len(L.walls) - 1)
        elif kind == "linept":
            x, y = L.line[i]
            L.line.insert(i + 1, (x + off, y + off)); self.sel = ("linept", i + 1)
        else:
            lst = self._lists()[kind]
            m = copy.copy(lst[i]); m.x += off; m.y += off
            lst.append(m); self.sel = (kind, len(lst) - 1)
        self.layout_changed()

    def rotate_sel(self, deg):
        if not self.sel or not self.editable():
            return
        kind, i = self.sel
        L = self.layout
        if kind not in ("wall", "sign", "start"):
            return
        self.checkpoint()
        if kind == "wall":
            L.walls[i].angle = (L.walls[i].angle + deg) % 360
        elif kind == "sign":
            L.signs[i].angle = (L.signs[i].angle + deg) % 360
        else:
            L.start = (L.start[0], L.start[1], (L.start[2] + deg + 180) % 360 - 180)
        self.layout_changed(refresh_props=True)

    def nudge(self, d):
        if not self.sel or not self.editable():
            return
        kind, i = self.sel
        self.checkpoint()
        x, y = self.position_of(self.sel)
        nx, ny = x + d[0], y + d[1]
        L = self.layout
        if kind == "wall":
            L.walls[i].cx, L.walls[i].cy = nx, ny
        elif kind == "start":
            L.start = (nx, ny, L.start[2])
        elif kind == "linept":
            L.line[i] = (nx, ny)
        else:
            m = self.marker(kind, i)
            m.x, m.y = nx, ny
        self.layout_changed(refresh_props=True)

    def close_line(self):
        if self.editable() and len(self.layout.line) > 2:
            self.checkpoint()
            self.layout.line.append(self.layout.line[0])
            self.layout_changed()

    def clear_line(self):
        if self.editable() and self.layout.line:
            self.checkpoint()
            self.layout.line.clear()
            self.layout_changed()

    def apply_floor(self, name, w, h):
        if not self.editable():
            return
        if not (50 <= w <= 5000 and 50 <= h <= 5000):
            messagebox.showerror("Floor size", "Width and height must be between 50 and 5000 cm.")
            self.props.show(None)
            return
        if (name, w, h) == (self.layout.name, self.layout.width, self.layout.height):
            return
        self.checkpoint()
        self.layout.name, self.layout.width, self.layout.height = name, w, h
        self.canvas.fit_view()
        self.layout_changed(refresh_props=True)

    # ------------------------------------------------------ undo / redo
    def _swap_layout(self, new: Layout):
        self.layout = new
        self.sel = None
        self.engine.reset(new, quiet=True)
        self.props.show(None)
        self.dirty = True
        self._update_title()

    def undo(self):
        if not self.editable():
            return
        new = self.history.undo(self.layout)
        if new:
            self._swap_layout(new)

    def redo(self):
        if not self.editable():
            return
        new = self.history.redo(self.layout)
        if new:
            self._swap_layout(new)

    # ------------------------------------------------------------- files
    def _confirm_discard(self) -> bool:
        if not self.dirty:
            return True
        return messagebox.askyesno("Unsaved layout", "Discard unsaved changes to the layout?")

    def _load_layout_obj(self, lay: Layout, path: Optional[str] = None):
        self.layout = lay
        self.layout_file = path
        self.history.clear()
        self.sel = None
        self.engine.reset(lay, quiet=True)
        self.props.show(None)
        self.canvas.fit_view()
        self.dirty = False
        self._update_title()

    def new_from_template(self, name):
        if self.editable() and self._confirm_discard():
            self._load_layout_obj(templates.build(name))
            self.status.set(f"New layout from template '{name}'")

    def open_layout(self):
        if not (self.editable() and self._confirm_discard()):
            return
        d = os.path.join(REPO, "layouts")
        p = filedialog.askopenfilename(initialdir=d if os.path.isdir(d) else None,
                                       filetypes=[("Layout JSON", "*.json")])
        if p:
            try:
                self._load_layout_obj(Layout.load(p), p)
            except Exception as ex:
                messagebox.showerror("Open layout", str(ex))

    def save_layout(self, as_new: bool = False):
        p = self.layout_file
        if as_new or not p:
            d = os.path.join(REPO, "layouts")
            p = filedialog.asksaveasfilename(initialdir=d if os.path.isdir(d) else None, defaultextension=".json",
                                             initialfile=os.path.basename(self.layout_file or "layout.json"),
                                             filetypes=[("Layout JSON", "*.json")])
        if p:
            self.layout.save(p)
            self.layout_file = p
            self.dirty = False
            self._update_title()
            self.status.set("Saved " + p)

    def _update_title(self):
        name = os.path.basename(self.layout_file) if self.layout_file else self.layout.name
        self.root.title(f"Magician Go simulator - {name}{' *' if self.dirty else ''}")

    # -------------------------------------------------------- background
    def set_background(self):
        if Image is None:
            messagebox.showinfo("Background image", "Background images need Pillow:\n\n    pip install Pillow")
            return
        if not self.editable():
            return
        p = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp"), ("All", "*.*")])
        if not p:
            return
        w = simpledialog.askfloat("Background width", "How wide is the picture in real life (cm)?\n"
                                  "(The aspect ratio is kept. Adjust later in Background settings.)",
                                  initialvalue=self.layout.width, minvalue=10, maxvalue=5000)
        if w:
            self.checkpoint()
            self.layout.background = Background(path=p, x=0, y=0, width=w, opacity=0.5)
            self.layout_changed()

    def background_settings(self):
        bg = self.layout.background
        if not bg:
            messagebox.showinfo("Background", "No background image. Use File > Set background image first.")
            return
        top = tk.Toplevel(self.root)
        top.title("Background settings")
        top.transient(self.root)
        vars_ = {}
        for r, (label, key) in enumerate((("left (cm)", "x"), ("bottom (cm)", "y"), ("width (cm)", "width"),
                                          ("opacity 0-1", "opacity"))):
            ttk.Label(top, text=label).grid(row=r, column=0, padx=8, pady=4, sticky=tk.W)
            v = tk.StringVar(value=str(getattr(bg, key)))
            ttk.Entry(top, textvariable=v, width=10).grid(row=r, column=1, padx=8)
            vars_[key] = v

        def apply():
            try:
                vals = {k: float(v.get()) for k, v in vars_.items()}
            except ValueError:
                return
            self.checkpoint()
            bg.x, bg.y, bg.width = vals["x"], vals["y"], max(5.0, vals["width"])
            bg.opacity = max(0.05, min(1.0, vals["opacity"]))
            self.layout_changed()
            top.destroy()

        ttk.Button(top, text="Apply", command=apply).grid(row=4, column=0, columnspan=2, pady=8)

    def remove_background(self):
        if self.layout.background and self.editable():
            self.checkpoint()
            self.layout.background = None
            self.layout_changed()

    # ---------------------------------------------------------- scripts
    def _load_default_script(self):
        p = os.path.join(REPO, "examples", "01_square.py")
        if os.path.exists(p):
            self.load_script(p, load_layout=False)

    def load_script(self, path, load_layout: bool = True):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.editor.delete("1.0", tk.END)
        self.editor.insert("1.0", text)
        self.script_file = path
        self.script_lbl.config(text="Script: " + os.path.basename(path))
        if load_layout and not self.runner.running:
            lay = layout_for_script(text, path)
            if lay and self._confirm_discard():
                self._load_layout_obj(lay, find_file(layout_ref(text), path))
                self.status.set("Loaded the layout named in the script header")

    def open_script(self):
        d = os.path.join(REPO, "validation")
        p = filedialog.askopenfilename(initialdir=d if os.path.isdir(d) else None, filetypes=[("Python", "*.py")])
        if p:
            self.load_script(p)

    def save_script(self):
        d = os.path.join(REPO, "examples")
        p = filedialog.asksaveasfilename(initialdir=d if os.path.isdir(d) else None, defaultextension=".py",
                                         initialfile=os.path.basename(self.script_file or "my_script.py"))
        if p:
            with open(p, "w", encoding="utf-8") as f:
                f.write(self.editor.get("1.0", "end-1c"))
            self.script_file = p
            self.script_lbl.config(text="Script: " + os.path.basename(p))

    # ------------------------------------------------------------ robot
    def load_profile(self):
        d = os.path.join(REPO, "profiles")
        p = filedialog.askopenfilename(initialdir=d if os.path.isdir(d) else None, filetypes=[("Profile JSON", "*.json")])
        if p:
            self._set_profile(Profile.load(p), p)

    def save_profile(self):
        d = os.path.join(REPO, "profiles")
        p = filedialog.asksaveasfilename(initialdir=d if os.path.isdir(d) else None, defaultextension=".json",
                                         initialfile="my_robot.json")
        if p:
            self.profile.save(p)
            self.profile_file = p
            self.status.set("Saved robot profile " + p)

    def default_profile_cmd(self):
        self._set_profile(Profile(), None)

    def _set_profile(self, prof: Profile, path):
        if not self.editable():
            return
        self.profile, self.profile_file = prof, path
        self.engine.profile = prof
        self.noise.set(prof.sensor_noise)
        self.safety.set(prof.safety_switch)
        self.engine.reset(self.layout, quiet=True)
        self.status.set("Robot profile: " + (os.path.basename(path) if path else "built-in defaults"))

    def _flags_changed(self):
        self.engine.raise_on_collision = self.stop_on_hit.get()
        self.profile.sensor_noise = self.noise.get()
        self.profile.safety_switch = self.safety.get()
        self.engine.safety_switch = self.safety.get()

    def _update_api_label(self):
        label = os.path.basename(self.api_path) if self.api_path else "not configured (--api)"
        self.api_lbl.config(text="DobotLab class: " + label)

    def run_script(self):
        if self.runner.running:
            return
        self._flags_changed()
        self.engine.speed = float(self.speed_var.get()[:-1])
        if self.reset_before.get():
            self.engine.reset()
            self.engine.safety_switch = self.safety.get()
        self.engine.paused = False
        self.pause_btn.config(text="Pause")
        self.sel = None
        self.props.show(None)
        self.runner.api_path = self.api_path
        self.runner.start(self.editor.get("1.0", "end-1c"))

    def toggle_pause(self):
        self.engine.paused = not self.engine.paused
        self.pause_btn.config(text="Resume" if self.engine.paused else "Pause")

    def stop_script(self):
        self.engine.paused = False
        self.pause_btn.config(text="Pause")
        if self.runner.running:
            self.engine.request_stop()
        self.engine.set_continuous(0.0, 0.0, 0.0)

    def reset_robot(self):
        self.stop_script()
        self.runner.join(2.0)
        self.engine.clear_stop()
        self.engine.reset()
        self.engine.safety_switch = self.safety.get()

    def clear_log(self):
        self.log.config(state=tk.NORMAL)
        self.log.delete("1.0", tk.END)
        self.log.config(state=tk.DISABLED)

    def quit(self):
        if not self._confirm_discard():
            return
        self.shutdown()
        self.root.destroy()

    def shutdown(self):
        """Stop timers, the running script and the physics thread (safe to call twice)."""
        try:
            self.root.after_cancel(self._after_id)
        except Exception:
            pass
        self.engine.request_stop()
        self.engine.close()

    # --------------------------------------------------------------- tick
    def _tick(self):
        try:
            self._update_log()
            self._update_readout()
            self.canvas.draw()
            busy = self.runner.running
            self.run_btn.state(["disabled"] if busy else ["!disabled"])
            self.undo_btn.state(["!disabled"] if self.history.can_undo() and not busy else ["disabled"])
            self.redo_btn.state(["!disabled"] if self.history.can_redo() and not busy else ["disabled"])
        finally:
            self._after_id = self.root.after(40, self._tick)

    def _append_log(self, text, tag=None):
        self.log.config(state=tk.NORMAL)
        self.log.insert(tk.END, text + "\n", tag)
        if int(self.log.index("end-1c").split(".")[0]) > 1500:
            self.log.delete("1.0", "300.0")
        self.log.see(tk.END)
        self.log.config(state=tk.DISABLED)

    def _update_log(self):
        eng = self.engine
        with eng.lock:
            new = eng.event_count - self.log_shown
            events = list(eng.events)[-new:] if new > 0 else []
            self.log_shown = eng.event_count
        for t, msg in events:
            if msg.startswith("Get") and not self.log_reads.get():
                continue
            self._append_log(f"{t:7.2f}s  {msg}", "warn" if ("COLLISION" in msg or "WARNING" in msg or "ALARM" in msg) else None)
        try:
            while True:
                self._append_log(self.out_q.get_nowait(), "script")
        except queue.Empty:
            pass

    def _update_readout(self):
        eng = self.engine
        s = eng.snapshot()
        with eng.lock:
            us = eng.ultrasonic()
            ang, _ = eng.line_angle()
        unit = eng.profile.us_unit
        vx, vy, w = s["vel"]
        a = s["arm"]
        lines = [
            f"sim time   {s['t']:8.2f} s   {'PAUSED' if eng.paused else s['motion']}",
            f"odometer   x {s['odom'][0]:8.1f}  y {s['odom'][1]:8.1f}  yaw {s['odom'][2]:7.1f}",
            f"world      x {s['x']:8.1f}  y {s['y']:8.1f}  yaw {s['yaw']:7.1f}",
            f"velocity   {vx:6.1f} {vy:6.1f} cm/s   {w:6.1f} deg/s",
            f"ultrasonic F {us['front']:5.1f}  B {us['back']:5.1f}  L {us['left']:5.1f}  R {us['right']:5.1f} {unit}",
            f"line cam   {'-' if ang is None else f'{ang:6.1f} deg'}     safety {'ON' if s['safety'] else 'off'}",
            f"battery    {s['battery'][0]:.2f} V   {s['battery'][1]:.1f} %",
            f"travelled  {s['distance'] / 100:.2f} m    waypoints {len(s['visited'])}/{len(self.layout.waypoints)}",
            f"arm        {a['pose']}  suction {'on' if a['suction'] else 'off'}  camera mode {a['cam_mode']}",
            ("ALARM: " + s["alarm"]) if s["alarm"] else ("COLLIDED" if s["collided"] else "no alarm"),
        ]
        self.readout.config(state=tk.NORMAL)
        self.readout.delete("1.0", tk.END)
        self.readout.insert("1.0", "\n".join(lines))
        self.readout.config(state=tk.DISABLED)


def launch(layout_path=None, script_path=None, profile_path=None, api_path=None):
    root = tk.Tk()
    App(root, layout_path, script_path, profile_path, api_path)
    root.mainloop()
