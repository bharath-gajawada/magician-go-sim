"""2-D geometry helpers. Units: centimetres and degrees (CCW positive)."""
from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple

Vec = Tuple[float, float]
Polygon = Sequence[Vec]


def rot(v: Vec, deg: float) -> Vec:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def wrap180(a: float) -> float:
    """Wrap an angle to (-180, 180]."""
    a = (a + 180.0) % 360.0 - 180.0
    return 180.0 if a == -180.0 else a


def oriented_rect(cx: float, cy: float, w: float, h: float, angle_deg: float) -> List[Vec]:
    """Corners of a w x h rectangle centred on (cx, cy), rotated by angle_deg (CCW)."""
    hw, hh = w / 2.0, h / 2.0
    out = []
    for p in ((hw, hh), (-hw, hh), (-hw, -hh), (hw, -hh)):
        r = rot(p, angle_deg)
        out.append((cx + r[0], cy + r[1]))
    return out


def robot_polygon(x: float, y: float, yaw: float, length: float, width: float) -> List[Vec]:
    """Chassis outline: index 0 = front-left, 1 = rear-left, 2 = rear-right, 3 = front-right."""
    hl, hw = length / 2.0, width / 2.0
    out = []
    for p in ((hl, hw), (-hl, hw), (-hl, -hw), (hl, -hw)):
        r = rot(p, yaw)
        out.append((x + r[0], y + r[1]))
    return out


def _axes(poly: Polygon) -> List[Vec]:
    axes = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ex, ey = b[0] - a[0], b[1] - a[1]
        n = math.hypot(ex, ey) or 1.0
        axes.append((-ey / n, ex / n))
    return axes


def _project(poly: Polygon, axis: Vec) -> Tuple[float, float]:
    d = [p[0] * axis[0] + p[1] * axis[1] for p in poly]
    return min(d), max(d)


def polygons_intersect(a: Polygon, b: Polygon) -> bool:
    """Separating-axis test for two convex polygons."""
    for ax in _axes(a) + _axes(b):
        a0, a1 = _project(a, ax)
        b0, b1 = _project(b, ax)
        if a1 < b0 or b1 < a0:
            return False
    return True


def point_in_polygon(p: Vec, poly: Polygon) -> bool:
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > p[1]) != (y2 > p[1]):
            xin = (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1
            if p[0] < xin:
                inside = not inside
    return inside


def ray_polygon(ox: float, oy: float, dx: float, dy: float, poly: Polygon) -> Optional[float]:
    """Distance along a unit-direction ray to the first polygon edge it crosses, else None."""
    best: Optional[float] = None
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        ex, ey = x2 - x1, y2 - y1
        denom = dx * ey - dy * ex
        if abs(denom) < 1e-12:
            continue
        t = ((x1 - ox) * ey - (y1 - oy) * ex) / denom
        u = ((x1 - ox) * dy - (y1 - oy) * dx) / denom
        if t >= 0 and 0 <= u <= 1 and (best is None or t < best):
            best = t
    if best is None and point_in_polygon((ox, oy), poly):
        return 0.0
    return best


def ray_floor_exit(ox: float, oy: float, dx: float, dy: float, w: float, h: float) -> float:
    """Distance from an inside point to the floor boundary along a unit ray."""
    best = float("inf")
    if dx > 1e-12:
        best = min(best, (w - ox) / dx)
    elif dx < -1e-12:
        best = min(best, (0 - ox) / dx)
    if dy > 1e-12:
        best = min(best, (h - oy) / dy)
    elif dy < -1e-12:
        best = min(best, (0 - oy) / dy)
    return max(best, 0.0)


def nearest_on_polyline(p: Vec, line: Sequence[Vec]):
    """(distance, segment_index, t, nearest_point) for the closest point on a polyline."""
    best = (float("inf"), 0, 0.0, tuple(line[0]))
    for i in range(len(line) - 1):
        a, b = line[i], line[i + 1]
        abx, aby = b[0] - a[0], b[1] - a[1]
        l2 = abx * abx + aby * aby
        t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * abx + (p[1] - a[1]) * aby) / l2))
        q = (a[0] + t * abx, a[1] + t * aby)
        d = math.hypot(p[0] - q[0], p[1] - q[1])
        if d < best[0]:
            best = (d, i, t, q)
    return best


def point_ahead_on_polyline(line: Sequence[Vec], seg: int, t: float, ahead: float) -> Vec:
    """Walk `ahead` along the polyline from (seg, t); extrapolates past the last segment."""
    a, b = line[seg], line[seg + 1]
    remaining = ahead + t * math.hypot(b[0] - a[0], b[1] - a[1])
    i = seg
    while True:
        a, b = line[i], line[i + 1]
        seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
        if remaining <= seg_len or i == len(line) - 2:
            f = 1.0 if seg_len == 0 else remaining / seg_len
            return (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))
        remaining -= seg_len
        i += 1
