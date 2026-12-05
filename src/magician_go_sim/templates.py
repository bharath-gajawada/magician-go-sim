"""Ready-made layouts for the layout builder (File > New from template) and `go-sim templates`."""
from __future__ import annotations

import math
from typing import Callable, Dict, List, Tuple

from .core.layout import Layout, Marker, Wall

T = 3.0  # default wall thickness, cm


def _wall(x0, y0, x1, y1, t=T) -> Wall:
    """Wall between two points (any direction) with thickness t."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    length = math.hypot(x1 - x0, y1 - y0)
    return Wall(cx, cy, length + t, t, math.degrees(math.atan2(y1 - y0, x1 - x0)))


def blank() -> Layout:
    return Layout(name="Blank floor", width=300, height=200, start=(40, 40, 0))


def room_with_obstacles() -> Layout:
    L = Layout(name="Room with obstacles", width=300, height=200, start=(40, 40, 0))
    L.walls = [Wall(120, 100, 8, 70), Wall(190, 45, 40, 8), Wall(240, 170, 50, 8, 30)]
    L.waypoints = [Marker(60, 150), Marker(160, 160), Marker(260, 60)]
    return L


def corridor() -> Layout:
    """60 cm wide corridor running east, then turning north (x 160-220)."""
    L = Layout(name="L-shaped corridor", width=300, height=250, start=(30, 40, 0))
    L.walls = [_wall(0, 10, 220, 10), _wall(220, 10, 220, 250), _wall(0, 70, 160, 70), _wall(160, 70, 160, 250)]
    L.waypoints = [Marker(90, 40), Marker(190, 40), Marker(190, 200)]
    return L


def maze() -> Layout:
    """4 x 3 cell maze, 70 cm cells, entrance bottom-left."""
    c = 70.0
    L = Layout(name="Maze 4x3", width=4 * c + 20, height=3 * c + 20, start=(10 + c / 2, 10 + c / 2, 0))
    ox, oy = 10.0, 10.0
    h = [(1, 1), (2, 1), (0, 2), (1, 2), (3, 2)]       # horizontal walls above row j at column i  (i, j)
    v = [(1, 0), (2, 1), (3, 1), (2, 2)]               # vertical walls right of column i-1 at row j (i, j)
    for i in range(4):
        L.walls.append(_wall(ox + i * c, oy + 3 * c, ox + (i + 1) * c, oy + 3 * c))
        L.walls.append(_wall(ox + i * c, oy, ox + (i + 1) * c, oy))
    for j in range(3):
        L.walls.append(_wall(ox, oy + j * c, ox, oy + (j + 1) * c))
        L.walls.append(_wall(ox + 4 * c, oy + j * c, ox + 4 * c, oy + (j + 1) * c))
    for i, j in h:
        L.walls.append(_wall(ox + i * c, oy + j * c, ox + (i + 1) * c, oy + j * c))
    for i, j in v:
        L.walls.append(_wall(ox + i * c, oy + j * c, ox + i * c, oy + (j + 1) * c))
    L.waypoints = [Marker(ox + 3.5 * c, oy + 2.5 * c)]
    return L


def line_track_oval() -> Layout:
    L = Layout(name="Line track (oval)", width=300, height=200, start=(60, 30, 0))
    cx, cy, rx, ry = 150.0, 100.0, 100.0, 60.0
    pts = [(cx + rx * math.cos(a), cy + ry * math.sin(a)) for a in [math.radians(-90 + k * 10) for k in range(37)]]
    L.line = [(round(x, 1), round(y, 1)) for x, y in pts]
    L.start = (L.line[0][0], L.line[0][1] + 0.0, 0.0)
    return L


def warehouse() -> Layout:
    L = Layout(name="Warehouse aisles", width=360, height=240, start=(30, 30, 0))
    for k in range(3):
        L.walls.append(Wall(110 + k * 80, 120, 20, 130))
    L.waypoints = [Marker(70, 30), Marker(70, 200), Marker(150, 200), Marker(150, 30)]
    L.objects = [Marker(300, 60, "red", "cube"), Marker(300, 120, "blue", "cube"), Marker(300, 180, "green", "cube")]
    L.tags = [Marker(330, 120, tag_id=1)]
    return L


def obstacle_course() -> Layout:
    L = Layout(name="Obstacle course", width=400, height=180, start=(30, 90, 0))
    for k, y in enumerate((60, 120, 60, 120)):
        L.walls.append(Wall(100 + k * 70, y, 8, 80))
    L.waypoints = [Marker(370, 90)]
    return L


def robot_city() -> Layout:
    """Official map size 328 x 235 cm. Ring road, START and four signs are *approximate* (see docs)."""
    L = Layout(name="Robot city (approximate)", width=328, height=235, start=(40, 40, 0))
    m = 40.0
    L.line = [(m, m), (328 - m, m), (328 - m, 235 - m), (m, 235 - m), (m, m)]
    L.signs = [Marker(150, 55, name="stop", angle=0), Marker(280, 60, name="wh", angle=0),
               Marker(285, 180, name="apt", angle=90), Marker(120, 190, name="spm", angle=180)]
    L.notes = "Ring road and sign positions are placeholders; the official map geometry is not reproduced."
    return L


TEMPLATES: Dict[str, Tuple[str, Callable[[], Layout]]] = {
    "blank": ("Empty 300 x 200 cm floor", blank),
    "room": ("Room with a few obstacles and 3 waypoints", room_with_obstacles),
    "corridor": ("L-shaped corridor", corridor),
    "maze": ("4 x 3 cell maze", maze),
    "line_track": ("Closed oval line track for auto line tracing", line_track_oval),
    "warehouse": ("Shelf aisles with blocks and a tag", warehouse),
    "obstacle_course": ("Staggered walls for obstacle avoidance", obstacle_course),
    "robot_city": ("328 x 235 cm map size with ring road and signs (approximate)", robot_city),
}


def build(name: str) -> Layout:
    if name not in TEMPLATES:
        raise KeyError(f"unknown template {name!r}; choose from {', '.join(TEMPLATES)}")
    return TEMPLATES[name][1]()


def names() -> List[str]:
    return list(TEMPLATES)
