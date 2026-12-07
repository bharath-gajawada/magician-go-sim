"""The arena canvas: draws the layout and robot, and implements the layout-editing tools."""
from __future__ import annotations

import math
import tkinter as tk
from typing import Optional, Tuple

from ..core.geometry import oriented_rect, robot_polygon, rot
from ..core.layout import Marker, Wall
from . import theme as C

try:                                   # optional: background images
    from PIL import Image, ImageTk
except Exception:                      # pragma: no cover
    Image = ImageTk = None

HANDLE_PX = 6
ROTATE_OFFSET_PX = 26


class SimCanvas(tk.Canvas):
    def __init__(self, master, app):
        super().__init__(master, bg=C.BG, highlightthickness=0)
        self.app = app
        self.scale = 3.0                       # px per cm
        self.origin = (40.0, 40.0)             # screen position of world (0, 0)
        self.autofit = True
        self.drag: Optional[dict] = None
        self.draft: Optional[list] = None      # wall being drawn [x0, y0, x1, y1]
        self._bg_cache: Optional[tuple] = None
        self._pan: Optional[tuple] = None
        self._press_xy = (0, 0)
        self.bind("<ButtonPress-1>", self.on_press)
        self.bind("<B1-Motion>", self.on_drag)
        self.bind("<ButtonRelease-1>", self.on_release)
        self.bind("<Motion>", self.on_move)
        self.bind("<ButtonPress-2>", self.pan_start)
        self.bind("<B2-Motion>", self.pan_move)
        self.bind("<ButtonPress-3>", self.on_right_press)
        self.bind("<B3-Motion>", self.on_right_drag)
        self.bind("<ButtonRelease-3>", self.on_right_release)
        self.bind("<MouseWheel>", lambda e: self.zoom(1.15 if e.delta > 0 else 1 / 1.15, e.x, e.y))
        self.bind("<Button-4>", lambda e: self.zoom(1.15, e.x, e.y))
        self.bind("<Button-5>", lambda e: self.zoom(1 / 1.15, e.x, e.y))
        self.bind("<Configure>", lambda e: self.autofit and self.fit_view())
        self.bind("<Double-Button-1>", self.on_double)

    # ----------------------------------------------------------- transforms
    def w2s(self, x, y) -> Tuple[float, float]:
        return self.origin[0] + x * self.scale, self.origin[1] - y * self.scale

    def s2w(self, sx, sy) -> Tuple[float, float]:
        return (sx - self.origin[0]) / self.scale, (self.origin[1] - sy) / self.scale

    def fit_view(self):
        self.autofit = True
        L = self.app.layout
        cw, ch = max(self.winfo_width(), 200), max(self.winfo_height(), 200)
        pad = 40
        self.scale = max(0.2, min((cw - 2 * pad) / L.width, (ch - 2 * pad) / L.height))
        self.origin = ((cw - L.width * self.scale) / 2, (ch + L.height * self.scale) / 2)

    def zoom(self, f, sx=None, sy=None):
        self.autofit = False
        sx = self.winfo_width() / 2 if sx is None else sx
        sy = self.winfo_height() / 2 if sy is None else sy
        wx, wy = self.s2w(sx, sy)
        self.scale = max(0.2, min(40.0, self.scale * f))
        self.origin = (sx - wx * self.scale, sy + wy * self.scale)

    def pan_start(self, e):
        self._pan = (e.x, e.y, *self.origin)

    def pan_move(self, e):
        if self._pan:
            self.autofit = False
            x0, y0, ox, oy = self._pan
            self.origin = (ox + e.x - x0, oy + e.y - y0)

    # ------------------------------------------------------------ snapping
    def snap(self, v: float) -> float:
        s = self.app.snap_cm()
        return round(v / s) * s if s else v

    # ------------------------------------------------------------ hit tests
    def wall_handles(self, w: Wall):
        """[(kind, index, world_pos)] for the selected wall: 4 corners + rotate knob."""
        hs = [("corner", i, c) for i, c in enumerate(w.corners())]
        kx, ky = rot((0, w.h / 2 + ROTATE_OFFSET_PX / self.scale), w.angle)
        hs.append(("rotate", 0, (w.cx + kx, w.cy + ky)))
        return hs

    def hit(self, wx, wy):
        L = self.app.layout
        tol = 12 / self.scale
        sel = self.app.sel
        if sel and sel[0] == "wall" and sel[1] < len(L.walls):
            for kind, idx, (hx, hy) in self.wall_handles(L.walls[sel[1]]):
                if math.hypot(wx - hx, wy - hy) < (HANDLE_PX + 3) / self.scale:
                    return (kind, idx)
        if math.hypot(wx - L.start[0], wy - L.start[1]) < max(tol * 1.4, 8):
            return ("start", 0)
        for kind, items in (("waypoint", L.waypoints), ("object", L.objects), ("tag", L.tags), ("sign", L.signs)):
            for i in range(len(items) - 1, -1, -1):
                if math.hypot(wx - items[i].x, wy - items[i].y) < max(tol, 6):
                    return (kind, i)
        for i, p in enumerate(L.line):
            if math.hypot(wx - p[0], wy - p[1]) < tol:
                return ("linept", i)
        for i in range(len(L.walls) - 1, -1, -1):
            if L.walls[i].contains((wx, wy), pad=tol / 3):
                return ("wall", i)
        return None

    # ---------------------------------------------------------- mouse: edit
    def on_press(self, e):
        self.focus_set()
        self._press_xy = (e.x, e.y)
        app = self.app
        if not app.editable():
            return
        wx, wy = self.s2w(e.x, e.y)
        sx, sy = self.snap(wx), self.snap(wy)
        tool = app.tool.get()
        L = app.layout
        if tool == "select":
            h = self.hit(wx, wy)
            if h and h[0] in ("corner", "rotate"):
                app.checkpoint()
                w = L.walls[app.sel[1]]
                if h[0] == "corner":
                    opp = w.corners()[(h[1] + 2) % 4]
                    self.drag = {"mode": "resize", "opp": opp}
                else:
                    self.drag = {"mode": "rotate"}
                return
            app.select(h)
            if h:
                app.checkpoint()
                self.drag = {"mode": "move", "start": (wx, wy), "orig": app.position_of(h)}
            else:
                self.drag = None
        elif tool == "wall":
            self.draft = [sx, sy, sx, sy]
        elif tool == "start":
            app.checkpoint()
            L.start = (sx, sy, L.start[2])
            self.drag = {"mode": "aim"}
            app.layout_changed()
        elif tool == "waypoint":
            app.checkpoint()
            L.waypoints.append(Marker(sx, sy))
            app.select(("waypoint", len(L.waypoints) - 1)); app.layout_changed()
        elif tool == "line":
            app.checkpoint()
            L.line.append((sx, sy))
            app.select(("linept", len(L.line) - 1)); app.layout_changed()
        elif tool == "object":
            app.checkpoint()
            L.objects.append(Marker(sx, sy, app.obj_color.get(), app.obj_shape.get()))
            app.select(("object", len(L.objects) - 1)); app.layout_changed()
        elif tool == "tag":
            app.checkpoint()
            L.tags.append(Marker(sx, sy, tag_id=app.tag_id.get()))
            app.tag_id.set(app.tag_id.get() + 1)
            app.select(("tag", len(L.tags) - 1)); app.layout_changed()
        elif tool == "sign":
            app.checkpoint()
            L.signs.append(Marker(sx, sy, name=app.sign_name.get()))
            app.select(("sign", len(L.signs) - 1)); app.layout_changed()
        elif tool == "erase":
            h = self.hit(wx, wy)
            if h and h[0] not in ("start", "corner", "rotate"):
                app.checkpoint()
                app.delete(h)

    def on_drag(self, e):
        app = self.app
        if app.runner_busy():
            return
        wx, wy = self.s2w(e.x, e.y)
        L = app.layout
        d = self.drag
        tool = app.tool.get()
        if tool == "wall" and self.draft:
            self.draft[2], self.draft[3] = self.snap(wx), self.snap(wy)
        elif d is None:
            return
        elif d["mode"] == "aim":
            if math.hypot(wx - L.start[0], wy - L.start[1]) > 4:
                ang = math.degrees(math.atan2(wy - L.start[1], wx - L.start[0]))
                L.start = (L.start[0], L.start[1], round(ang / 5) * 5.0)
                app.layout_changed(refresh_props=True)
        elif d["mode"] == "move" and app.sel:
            sx0, sy0 = d["start"]
            ox, oy = d["orig"]
            nx, ny = self.snap(ox + wx - sx0), self.snap(oy + wy - sy0)
            kind, i = app.sel
            if kind == "wall":
                L.walls[i].cx, L.walls[i].cy = nx, ny
            elif kind == "start":
                L.start = (nx, ny, L.start[2])
            elif kind == "linept":
                L.line[i] = (nx, ny)
            else:
                m = app.marker(kind, i)
                m.x, m.y = nx, ny
            app.layout_changed(refresh_props=True)
        elif d["mode"] == "resize" and app.sel:
            w = L.walls[app.sel[1]]
            px, py = self.snap(wx), self.snap(wy)
            ox, oy = d["opp"]
            lx, ly = rot((px - ox, py - oy), -w.angle)
            w.w, w.h = max(2.0, abs(lx)), max(2.0, abs(ly))
            w.cx, w.cy = (px + ox) / 2, (py + oy) / 2
            app.layout_changed(refresh_props=True)
        elif d["mode"] == "rotate" and app.sel:
            w = L.walls[app.sel[1]]
            ang = math.degrees(math.atan2(wy - w.cy, wx - w.cx)) - 90.0
            step = 15.0 if (e.state & 0x1) else 5.0           # Shift = coarse steps
            w.angle = round(ang / step) * step
            app.layout_changed(refresh_props=True)

    def on_release(self, e):
        app = self.app
        if self.draft:
            x0, y0, x1, y1 = self.draft
            if abs(x1 - x0) >= 2 or abs(y1 - y0) >= 2:
                app.checkpoint()
                w = Wall.from_corners(x0, y0, x1, y1)
                w.w, w.h = max(w.w, 3.0), max(w.h, 3.0)          # a click-drag line becomes a 3 cm wall
                app.layout.walls.append(w)
                app.select(("wall", len(app.layout.walls) - 1))
                app.layout_changed()
            self.draft = None
        self.drag = None

    def on_double(self, e):
        if self.app.tool.get() == "select":
            self.app.focus_props()

    def on_move(self, e):
        wx, wy = self.s2w(e.x, e.y)
        self.app.cursor_moved(wx, wy)

    # -------------------------------------------------- right button: pan / menu
    def on_right_press(self, e):
        self._press_xy = (e.x, e.y)
        self.pan_start(e)
        self._rmoved = False

    def on_right_drag(self, e):
        if abs(e.x - self._press_xy[0]) + abs(e.y - self._press_xy[1]) > 4:
            self._rmoved = True
        if self._rmoved:
            self.pan_move(e)

    def on_right_release(self, e):
        if not self._rmoved and self.app.editable(quiet=True):
            wx, wy = self.s2w(e.x, e.y)
            h = self.hit(wx, wy)
            if h and h[0] not in ("corner", "rotate"):
                self.app.select(h)
                self.app.popup_menu(e.x_root, e.y_root)

    # --------------------------------------------------------------- drawing
    def draw(self):
        self.delete("all")
        app, L, eng = self.app, self.app.layout, self.app.engine
        snap = eng.snapshot()
        x0, y0 = self.w2s(0, L.height)
        x1, y1 = self.w2s(L.width, 0)
        self.create_rectangle(x0, y0, x1, y1, fill=C.FLOOR, outline=C.INK, width=2)
        self._draw_background(x0, y0)
        if app.show_grid.get():
            self._grid(x0, y0, x1, y1)

        if app.show_trail.get() and len(snap["trail"]) > 1:
            pts = [v for p in snap["trail"] for v in self.w2s(*p)]
            self.create_line(*pts, fill=C.TRAIL, width=2, dash=(4, 3))

        if len(L.line) > 1:
            pts = [v for p in L.line for v in self.w2s(*p)]
            self.create_line(*pts, fill="#111111", width=max(3, 2.0 * self.scale), capstyle=tk.ROUND,
                             joinstyle=tk.ROUND)
        for p in L.line:
            sx, sy = self.w2s(*p)
            self.create_oval(sx - 3, sy - 3, sx + 3, sy + 3, fill="#FFFFFF", outline="#111111")

        for w in L.walls:
            pts = [v for c in w.corners() for v in self.w2s(*c)]
            self.create_polygon(*pts, fill=C.WALL, outline=C.INK)
        if self.draft:
            a, b = self.w2s(self.draft[0], self.draft[3]), self.w2s(self.draft[2], self.draft[1])
            self.create_rectangle(*a, *b, outline=C.WALL, dash=(4, 3), width=2)

        for m in L.signs:
            self._draw_sign(m)
        for m in L.objects:
            self._draw_object(m)
        for m in L.tags:
            sx, sy = self.w2s(m.x, m.y)
            r = max(7, 3 * self.scale)
            self.create_rectangle(sx - r, sy - r, sx + r, sy + r, fill="#FFFFFF", outline="#111111", width=2)
            self.create_text(sx, sy, text=str(m.tag_id), font=("TkDefaultFont", 8, "bold"), fill="#111111")
        for i, m in enumerate(L.waypoints):
            sx, sy = self.w2s(m.x, m.y)
            done = i in snap["visited"]
            self.create_oval(sx - 9, sy - 9, sx + 9, sy + 9, fill=C.WAYPOINT if done else C.FLOOR,
                             outline=C.WAYPOINT, width=2)
            self.create_text(sx, sy, text=str(i + 1), fill="#FFFFFF" if done else C.INK,
                             font=("TkDefaultFont", 9, "bold"))

        sx, sy = self.w2s(L.start[0], L.start[1])
        ex, ey = self.w2s(L.start[0] + math.cos(math.radians(L.start[2])) * 18,
                          L.start[1] + math.sin(math.radians(L.start[2])) * 18)
        self.create_line(sx, sy, ex, ey, fill=C.START, width=2, arrow=tk.LAST)
        self.create_oval(sx - 5, sy - 5, sx + 5, sy + 5, outline=C.START, width=2)
        self.create_text(sx + 8, sy - 10, text="START", fill=C.START, font=("TkDefaultFont", 8, "bold"), anchor=tk.W)

        if app.show_fov.get():
            self._draw_fov(snap)
        if app.show_rays.get():
            with eng.lock:
                rays = eng.ultrasonic_rays()
            for _, o, e, _d in rays:
                self.create_line(*self.w2s(*o), *self.w2s(*e), fill=C.RAY)
                ex, ey = self.w2s(*e)
                self.create_oval(ex - 3, ey - 3, ex + 3, ey + 3, fill=C.RAY, outline="")
        self._draw_robot(snap)
        if app.sel:
            self._draw_selection()
        self.create_text(x1, y0 - 12, anchor=tk.E, fill=C.INK, font=("TkDefaultFont", 9),
                         text=f"{L.name}  -  floor {L.width:g} x {L.height:g} cm")

    def _draw_background(self, x0, y0):
        bg = self.app.layout.background
        if not bg or not bg.path or Image is None:
            return
        wpx = max(2, int(bg.width * self.scale))
        key = (bg.path, wpx, round(bg.opacity, 2))
        if not self._bg_cache or self._bg_cache[0] != key:
            try:
                img = Image.open(bg.path).convert("RGBA")
            except Exception:
                return
            hpx = max(2, int(wpx * img.height / img.width))
            img = img.resize((wpx, hpx))
            img.putalpha(img.getchannel("A").point(lambda a: int(a * bg.opacity)))
            self._bg_cache = (key, ImageTk.PhotoImage(img), hpx)
        _, photo, hpx = self._bg_cache
        sx, sy = self.w2s(bg.x, bg.y)
        self.create_image(sx, sy, image=photo, anchor=tk.SW)

    def _grid(self, x0, y0, x1, y1):
        L = self.app.layout
        step = next((s for s in (1, 2, 5, 10, 20, 50, 100, 200, 500) if s * self.scale >= 14), 500)
        major = step * 5
        v = 0.0
        while v <= L.width + 1e-6:
            sx, _ = self.w2s(v, 0)
            is_major = abs(v % major) < 1e-6
            self.create_line(sx, y0, sx, y1, fill=C.GRID_MAJOR if is_major else C.GRID)
            if is_major:
                self.create_text(sx, y1 + 11, text=f"{v:g}", fill=C.INK, font=("TkDefaultFont", 8))
            v += step
        v = 0.0
        while v <= L.height + 1e-6:
            _, sy = self.w2s(0, v)
            is_major = abs(v % major) < 1e-6
            self.create_line(x0, sy, x1, sy, fill=C.GRID_MAJOR if is_major else C.GRID)
            if is_major:
                self.create_text(x0 - 6, sy, text=f"{v:g}", anchor=tk.E, fill=C.INK, font=("TkDefaultFont", 8))
            v += step

    def _draw_object(self, m: Marker):
        sx, sy = self.w2s(m.x, m.y)
        col = C.COLOR_HEX.get(m.color, "#888888")
        r = max(5, 2.5 * self.scale)
        if m.shape == "ball":
            self.create_oval(sx - r, sy - r, sx + r, sy + r, fill=col, outline=C.INK)
        elif m.shape == "cylinder":
            self.create_oval(sx - r, sy - r, sx + r, sy + r, fill=col, outline=C.INK)
            self.create_oval(sx - r / 2, sy - r / 2, sx + r / 2, sy + r / 2, outline=C.INK)
        else:
            self.create_rectangle(sx - r, sy - r, sx + r, sy + r, fill=col, outline=C.INK)

    def _draw_sign(self, m: Marker):
        sx, sy = self.w2s(m.x, m.y)
        r = max(9, 4 * self.scale)
        pts = [v for c in oriented_rect(sx, sy, 2 * r, 2 * r, -m.angle) for v in c]
        self.create_polygon(*pts, fill="#FFF3F3", outline=C.SIGN, width=2)
        ex, ey = sx + math.cos(math.radians(m.angle)) * r * 1.3, sy - math.sin(math.radians(m.angle)) * r * 1.3
        self.create_line(sx, sy, ex, ey, fill=C.SIGN, arrow=tk.LAST)
        self.create_text(sx, sy + r + 8, text=m.name, fill=C.SIGN, font=("TkDefaultFont", 8, "bold"))

    def _draw_fov(self, snap):
        eng = self.app.engine
        p = eng.profile
        for off, fov, rmin, rmax in (((p.length_cm / 2, 0), p.car_cam_fov_deg, 0, p.car_cam_range_cm),
                                     ((0, 0), p.arm_cam_fov_deg, p.arm_cam_min_cm, p.arm_cam_max_cm)):
            ox, oy = rot(off, snap["yaw"])
            ox, oy = snap["x"] + ox, snap["y"] + oy
            n = 14
            arc = []
            for k in range(n + 1):
                a = math.radians(snap["yaw"] - fov / 2 + fov * k / n)
                arc.append((ox + math.cos(a) * rmax, oy + math.sin(a) * rmax))
            ring = [self.w2s(ox, oy)] + [self.w2s(*q) for q in arc] + [self.w2s(ox, oy)]
            self.create_line(*[v for q in ring for v in q], fill=C.FOV, dash=(3, 3))

    def _draw_robot(self, snap):
        p = self.app.engine.profile
        poly = robot_polygon(snap["x"], snap["y"], snap["yaw"], p.length_cm, p.width_cm)
        ground = [self.w2s(*point) for point in poly]
        height = max(5.0, p.width_cm * self.scale * 0.16)
        deck = [(x, y - height) for x, y in ground]
        hit = snap["collided"]
        outline = "#C92A2A" if hit else C.ROBOT

        self.create_polygon(*[v for point in ground for v in point], fill="#AEB8C1", outline="",
                            tags=("robot-shadow",))
        for lx, ly in ((0.32, 1), (0.32, -1), (-0.32, 1), (-0.32, -1)):
            offset = rot((lx * p.length_cm, ly * (p.width_cm / 2 + 0.5)), snap["yaw"])
            wheel = oriented_rect(snap["x"] + offset[0], snap["y"] + offset[1], 9.0, 3.5, snap["yaw"])
            self.create_polygon(*[v for point in wheel for v in self.w2s(*point)], fill="#34404A",
                                outline="#202A32", tags=("robot-wheel",))

        # Raised deck sides create depth while the unchanged ground outline stays true to the collision footprint.
        for a, b, color in ((0, 3, "#66737D"), (3, 2, "#48545E")):
            side = (ground[a], ground[b], deck[b], deck[a])
            self.create_polygon(*[v for point in side for v in point], fill=color, outline="#34404A",
                                tags=("robot-body",))
        self.create_polygon(*[v for point in ground for v in point], fill="", outline=outline,
                            width=2, tags=("robot-footprint",))
        self.create_polygon(*[v for point in deck for v in point], fill="#E9EDF0", outline=outline,
                            width=2 if hit else 1, tags=("robot-body",))

        cx, cy = self.w2s(snap["x"], snap["y"])
        top_cy = cy - height
        panel = oriented_rect(snap["x"], snap["y"], p.length_cm * 0.38, p.width_cm * 0.58, snap["yaw"])
        panel_points = [(self.w2s(*point)[0], self.w2s(*point)[1] - height - 1) for point in panel]
        self.create_polygon(*[v for point in panel_points for v in point], fill="#D6DEE4", outline="#9AA7B1",
                            tags=("robot-body",))

        front_left = (self.w2s(*poly[0])[0], self.w2s(*poly[0])[1] - height)
        front_right = (self.w2s(*poly[3])[0], self.w2s(*poly[3])[1] - height)
        self.create_line(*front_left, *front_right, fill="#2D74DA", width=max(2, self.scale * 1.4),
                         tags=("robot-bumper",))

        # A fixed arm silhouette is illustrative; arm motion is not physically modelled.
        arm_points = []
        for x_cm, y_cm in ((0, 0), (p.length_cm * 0.13, 0), (p.length_cm * 0.29, -p.width_cm * 0.10)):
            wx, wy = rot((x_cm, y_cm), snap["yaw"])
            sx, sy = self.w2s(snap["x"] + wx, snap["y"] + wy)
            arm_points.append((sx, sy - height - self.scale * 2))
        arm_width = max(2, min(7, self.scale * 1.6))
        self.create_line(*[v for point in arm_points for v in point], fill="#64727D", width=arm_width,
                         capstyle=tk.ROUND, joinstyle=tk.ROUND, tags=("robot-arm",))
        for sx, sy in arm_points[:2]:
            self.create_oval(sx - arm_width, sy - arm_width, sx + arm_width, sy + arm_width,
                             fill="#F4F6F7", outline="#596773", tags=("robot-arm",))
        tip_x, tip_y = arm_points[-1]
        tool_color = "#F59F00" if snap["arm"]["suction"] or snap["arm"]["grip"] else "#596773"
        self.create_oval(tip_x - 4, tip_y - 3, tip_x + 4, tip_y + 3, fill=tool_color, outline="#34404A",
                          tags=("robot-arm",))

        for idx, corner in zip((1, 2, 3, 4), (poly[0], poly[3], poly[2], poly[1])):
            r_, g_, b_, _ = snap["leds"][idx]
            lit = (r_, g_, b_) != (0, 0, 0)
            col = "#%02x%02x%02x" % tuple(max(0, min(255, v)) for v in (r_, g_, b_))
            sx, sy = self.w2s(*corner)
            sy -= height
            radius = max(3, min(6, self.scale * 1.5))
            self.create_oval(sx - radius, sy - radius, sx + radius, sy + radius,
                             fill=col if lit else "#87949E", outline="#34404A", tags=("robot-led",))
        if snap["alarm"] in ("obstacle", "low_battery"):
            self.create_text(cx, top_cy - p.width_cm * self.scale / 2 - 12, text="ALARM: " + snap["alarm"],
                             fill="#C92A2A", font=("TkDefaultFont", 9, "bold"))

    def _draw_selection(self):
        app, L = self.app, self.app.layout
        kind, i = app.sel
        try:
            if kind == "wall":
                w = L.walls[i]
                pts = [v for c in w.corners() for v in self.w2s(*c)]
                self.create_polygon(*pts, fill="", outline=C.SELECT, width=2, dash=(4, 2))
                tx, ty = rot((0, w.h / 2), w.angle)
                top = self.w2s(w.cx + tx, w.cy + ty)
                for hk, _, (hx, hy) in self.wall_handles(w):
                    sx, sy = self.w2s(hx, hy)
                    if hk == "corner":
                        self.create_rectangle(sx - HANDLE_PX, sy - HANDLE_PX, sx + HANDLE_PX, sy + HANDLE_PX,
                                              fill="#FFFFFF", outline=C.SELECT, width=2)
                    else:
                        self.create_line(*top, sx, sy, fill=C.SELECT)
                        self.create_oval(sx - HANDLE_PX, sy - HANDLE_PX, sx + HANDLE_PX, sy + HANDLE_PX,
                                         fill=C.SELECT, outline="#FFFFFF", width=2)
                return
            if kind == "start":
                x, y = L.start[0], L.start[1]
            elif kind == "linept":
                x, y = L.line[i]
            else:
                m = app.marker(kind, i)
                x, y = m.x, m.y
            sx, sy = self.w2s(x, y)
            self.create_oval(sx - 16, sy - 16, sx + 16, sy + 16, outline=C.SELECT, width=2, dash=(4, 2))
        except IndexError:
            app.sel = None
