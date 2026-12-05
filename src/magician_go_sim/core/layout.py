"""Floor layout: walls, line track, objects, tags, signs, waypoints, start pose.

World frame: centimetres, x right, y up, yaw in degrees (CCW positive).
JSON layout files are version 2 (cm). Version 1 files (mm, axis-aligned walls) are migrated on load.
"""
from __future__ import annotations

import copy
import json
import os
from dataclasses import asdict, dataclass, field
from typing import List, Optional, Tuple

from .geometry import Vec, oriented_rect, point_in_polygon

LAYOUT_VERSION = 2
COLORS = ["red", "yellow", "blue", "green", "orange", "purple"]   # first four match DobotLab block ids 0-3
SHAPES = ["cube", "ball", "cylinder"]
SIGN_NAMES = ["stop", "left", "right", "uturn", "wh", "apt", "spm"]  # names used in the official demos


@dataclass
class Wall:
    """Oriented rectangle: centre (cx, cy), size w x h in cm, rotated by `angle` degrees."""
    cx: float
    cy: float
    w: float
    h: float
    angle: float = 0.0

    def corners(self) -> List[Vec]:
        return oriented_rect(self.cx, self.cy, self.w, self.h, self.angle)

    def contains(self, p: Vec, pad: float = 0.0) -> bool:
        if pad:
            return point_in_polygon(p, oriented_rect(self.cx, self.cy, self.w + 2 * pad, self.h + 2 * pad, self.angle))
        return point_in_polygon(p, self.corners())

    @staticmethod
    def from_corners(x0: float, y0: float, x1: float, y1: float) -> "Wall":
        return Wall((x0 + x1) / 2, (y0 + y1) / 2, abs(x1 - x0), abs(y1 - y0), 0.0)


@dataclass
class Marker:
    """Waypoint, camera object, tag or sign (fields used depend on the list it lives in)."""
    x: float
    y: float
    color: str = "red"       # objects
    shape: str = "cube"      # objects
    tag_id: int = 0          # tags
    name: str = "stop"       # signs
    angle: float = 0.0       # signs: direction the sign faces (deg)


@dataclass
class Background:
    """Floor-plan image drawn under the layout (tracing aid only; ignored by the physics)."""
    path: str = ""
    x: float = 0.0           # lower-left corner, cm
    y: float = 0.0
    width: float = 100.0     # image width in cm (height keeps the aspect ratio)
    opacity: float = 0.5


@dataclass
class Layout:
    name: str = "Untitled"
    width: float = 300.0     # floor size, cm
    height: float = 200.0
    walls: List[Wall] = field(default_factory=list)
    line: List[Vec] = field(default_factory=list)          # black line track
    objects: List[Marker] = field(default_factory=list)    # coloured blocks / props
    tags: List[Marker] = field(default_factory=list)       # AprilTag-style tags
    signs: List[Marker] = field(default_factory=list)      # guide signs for the chassis camera
    waypoints: List[Marker] = field(default_factory=list)  # your own markers (turn amber when reached)
    start: Tuple[float, float, float] = (30.0, 30.0, 0.0)  # x, y, yaw
    background: Optional[Background] = None
    notes: str = ""

    # ---------------------------------------------------------------- JSON
    def to_dict(self) -> dict:
        d = {
            "version": LAYOUT_VERSION,
            "units": {"length": "cm", "angle": "deg", "yaw": "CCW positive"},
            "name": self.name,
            "notes": self.notes,
            "floor": {"width": self.width, "height": self.height},
            "start": {"x": self.start[0], "y": self.start[1], "yaw": self.start[2]},
            "walls": [asdict(w) for w in self.walls],
            "line": [list(p) for p in self.line],
            "objects": [asdict(o) for o in self.objects],
            "tags": [asdict(t) for t in self.tags],
            "signs": [asdict(s) for s in self.signs],
            "waypoints": [asdict(w) for w in self.waypoints],
        }
        if self.background and self.background.path:
            d["background"] = asdict(self.background)
        return d

    @staticmethod
    def from_dict(d: dict) -> "Layout":
        if d.get("version", 1) < 2:
            d = _migrate_v1(d)
        fl = d.get("floor", {})
        s = d.get("start", {})
        lay = Layout(
            name=d.get("name", "Untitled"), notes=d.get("notes", ""),
            width=float(fl.get("width", 300)), height=float(fl.get("height", 200)),
            start=(float(s.get("x", 30)), float(s.get("y", 30)), float(s.get("yaw", 0))),
        )
        lay.walls = [Wall(**w) for w in d.get("walls", [])]
        lay.line = [(float(p[0]), float(p[1])) for p in d.get("line", [])]
        lay.objects = [Marker(**o) for o in d.get("objects", [])]
        lay.tags = [Marker(**o) for o in d.get("tags", [])]
        lay.signs = [Marker(**o) for o in d.get("signs", [])]
        lay.waypoints = [Marker(**o) for o in d.get("waypoints", [])]
        if d.get("background"):
            lay.background = Background(**d["background"])
        return lay

    def copy(self) -> "Layout":
        return Layout.from_dict(copy.deepcopy(self.to_dict()))

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @staticmethod
    def load(path: str) -> "Layout":
        with open(path, "r", encoding="utf-8") as f:
            lay = Layout.from_dict(json.load(f))
        if lay.background and lay.background.path and not os.path.isabs(lay.background.path):
            lay.background.path = os.path.join(os.path.dirname(os.path.abspath(path)), lay.background.path)
        return lay

    # ------------------------------------------------------------- helpers
    def wall_polygons(self) -> List[List[Vec]]:
        return [w.corners() for w in self.walls]


def _migrate_v1(d: dict) -> dict:
    """v1 used millimetres and axis-aligned rectangles {x0, y0, x1, y1}."""
    k = 0.1
    out = copy.deepcopy(d)
    out["version"] = 2
    fl = d.get("floor", {})
    out["floor"] = {"width": fl.get("width", 3000) * k, "height": fl.get("height", 2000) * k}
    s = d.get("start", {})
    out["start"] = {"x": s.get("x", 300) * k, "y": s.get("y", 300) * k, "yaw": s.get("yaw", 0)}
    out["walls"] = [
        asdict(Wall.from_corners(w["x0"] * k, w["y0"] * k, w["x1"] * k, w["y1"] * k)) for w in d.get("walls", [])
    ]
    out["line"] = [[p[0] * k, p[1] * k] for p in d.get("line", [])]
    for key in ("objects", "tags", "waypoints"):
        out[key] = [dict(m, x=m["x"] * k, y=m["y"] * k) for m in d.get(key, [])]
    return out
