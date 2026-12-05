"""Simulation engine for the Dobot Magician Go chassis.

The engine owns the robot state and advances it in fixed 10 ms steps. Two modes:
  * realtime=True  - a physics thread runs at `speed` x real time (GUI).
  * realtime=False - the calling thread steps the simulation itself (headless, deterministic, fast).
Units: cm, cm/s, degrees, deg/s, seconds.  World frame: x right, y up.  Body frame: x forward, y left.
"""
from __future__ import annotations

import math
import random
import threading
import time
from collections import deque
from typing import Callable, Deque, Dict, List, Optional, Tuple

from .geometry import (nearest_on_polyline, point_ahead_on_polyline, polygons_intersect, ray_floor_exit,
                       ray_polygon, robot_polygon, rot, wrap180)
from .layout import COLORS, Layout, Marker
from .profile import Profile

DT = 0.01
# the script runner swaps in a simulated clock for user scripts; the engine must keep the real one
_real_sleep = time.sleep
_real_perf = time.perf_counter

BLOCK_IDS = {c: i for i, c in enumerate(COLORS)}   # red 0, yellow 1, blue 2, green 3 (official demo ids)


class SimStopped(Exception):
    """Raised inside the user's script when Stop is pressed."""


class SimCollision(Exception):
    """Raised inside the user's script on collision when 'stop on collision' is enabled."""


# ------------------------------------------------------------------ motions
class _Motion:
    label = "motion"

    def __init__(self, delay: float = 0.0):
        self.finished = False
        self.aborted: Optional[str] = None
        self.delay = delay

    def step(self, eng: "Engine", dt: float) -> bool:
        raise NotImplementedError


class _Rel(_Motion):
    """Relative move in the body frame; each axis runs at its own speed."""

    def __init__(self, dx, dy, vx, vy, p: Profile):
        super().__init__(p.command_latency_s)
        self.rx, self.ry = dx, dy
        self.vx = min(abs(vx) or p.default_linear_cm_s, p.max_speed_cm_s)
        self.vy = min(abs(vy) or p.default_linear_cm_s, p.max_speed_cm_s)
        self.label = f"move dist ({dx:g}, {dy:g}) cm"

    def step(self, eng, dt):
        mx = math.copysign(min(abs(self.rx), self.vx * dt), self.rx)
        my = math.copysign(min(abs(self.ry), self.vy * dt), self.ry)
        if not eng._apply_body(mx, my, 0.0):
            return True
        self.rx -= mx
        self.ry -= my
        return abs(self.rx) < 1e-9 and abs(self.ry) < 1e-9


class _Rotate(_Motion):
    def __init__(self, angle, rate, p: Profile):
        super().__init__(p.command_latency_s)
        self.remaining = angle
        self.rate = abs(rate) or p.default_angular_deg_s
        self.label = f"rotate {angle:g} deg"

    def step(self, eng, dt):
        d = math.copysign(min(abs(self.remaining), self.rate * dt), self.remaining)
        if not eng._apply_body(0.0, 0.0, d):
            return True
        self.remaining -= d
        return abs(self.remaining) < 1e-9


class _GoTo(_Motion):
    """Straight line to an absolute world point at constant speed (heading unchanged)."""

    def __init__(self, tx, ty, speed, p: Profile, label=""):
        super().__init__(p.command_latency_s)
        self.tx, self.ty = tx, ty
        self.speed = min(abs(speed) or p.default_linear_cm_s, p.max_speed_cm_s)
        self.label = label or f"go to ({tx:.1f}, {ty:.1f}) cm"

    def step(self, eng, dt):
        dx, dy = self.tx - eng.x, self.ty - eng.y
        dist = math.hypot(dx, dy)
        if dist < 1e-6:
            return True
        s = min(dist, self.speed * dt)
        if not eng._apply_world(dx / dist * s, dy / dist * s, 0.0):
            return True
        return dist - s < 1e-6


class _Arc(_Motion):
    """Arc about a world-frame centre; yaw turns with the arc."""

    def __init__(self, cx, cy, radius, velocity, sweep, p: Profile, label):
        super().__init__(p.command_latency_s)
        self.cx, self.cy = cx, cy
        v = min(abs(velocity), p.max_speed_cm_s)
        self.w = math.degrees(v / max(radius, 0.1))
        self.remaining = sweep
        self.label = label

    def step(self, eng, dt):
        d = math.copysign(min(abs(self.remaining), self.w * dt), self.remaining)
        px, py = rot((eng.x - self.cx, eng.y - self.cy), d * eng.profile.rotation_scale)
        if not eng._apply_pose(self.cx + px, self.cy + py, eng.yaw + d * eng.profile.rotation_scale, check_safety=True):
            return True
        self.remaining -= d
        return abs(self.remaining) < 1e-9


# ------------------------------------------------------------------- engine
class Engine:
    def __init__(self, layout: Optional[Layout] = None, profile: Optional[Profile] = None, realtime: bool = True):
        self.layout = layout or Layout()
        self.profile = profile or Profile()
        self.realtime = realtime
        self.speed = 1.0                      # sim seconds per real second (realtime mode)
        self.lock = threading.RLock()
        self.cv = threading.Condition(self.lock)
        self.raise_on_collision = False
        self.paused = False
        self._stop = False
        self._alive = True
        self._thread: Optional[threading.Thread] = None
        self.events: Deque[Tuple[float, str]] = deque(maxlen=4000)
        self.event_count = 0
        self.reset()
        if realtime:
            self._thread = threading.Thread(target=self._loop, name="sim-physics", daemon=True)
            self._thread.start()

    # ------------------------------------------------------------ lifecycle
    def reset(self, layout: Optional[Layout] = None, quiet: bool = False) -> None:
        with self.lock:
            if layout is not None:
                self.layout = layout
            self._wall_polys = self.layout.wall_polygons()
            sx, sy, syaw = self.layout.start
            self.x, self.y, self.yaw = sx, sy, syaw
            self.odom_origin = (sx, sy, syaw)
            self.t = 0.0
            self.cmd = (0.0, 0.0, 0.0)
            self.vel = (0.0, 0.0, 0.0)
            self.acc = (0.0, 0.0, 0.0)
            self.queue: Deque[_Motion] = deque()
            self.motion: Optional[_Motion] = None
            self.collided = False
            self.alarm = ""                        # "", "obstacle", "low_battery", "collision"
            self._alarm_logged_at = -10.0
            self.battery_pct = 100.0
            self.leds = {i: (0, 0, 0, "off") for i in (1, 2, 3, 4)}
            self.buzzer: List[Tuple[float, int, int, int]] = []
            self.running_mode = 0
            self.closed_loop = (False, 0.0)
            self.trace_on = False
            self.trace_speed = self.profile.default_linear_cm_s
            self.trace_pid = (0.5, 0.0, 0.5)
            self._trace_i = 0.0
            self._trace_prev = 0.0
            self._trace_clock = 0.0
            self._trace_out = (0.0, 0.0, 0.0)
            self.safety_switch = self.profile.safety_switch
            self.arm = {"x": 200.0, "y": 0.0, "z": 100.0, "r": 0.0, "suction": False, "grip": False,
                        "pose": "home", "cam_mode": 0}
            self.trail: List[Tuple[float, float]] = [(sx, sy)]
            self.visited: set = set()
            self.distance = 0.0
            self._stop = False
            self.paused = False
            if not quiet:
                self.log("reset: pose (%.1f, %.1f, %.0f deg)" % (sx, sy, syaw))

    def close(self) -> None:
        self._alive = False
        with self.cv:
            self.cv.notify_all()

    def request_stop(self) -> None:
        self._stop = True
        with self.cv:
            self.cv.notify_all()

    def clear_stop(self) -> None:
        self._stop = False

    def check(self) -> None:
        """Called by the script-side API on every call: block while paused, raise when stopped."""
        while self.paused and not self._stop:
            _real_sleep(0.03)
        if self._stop:
            raise SimStopped()

    def log(self, msg: str) -> None:
        with self.lock:
            self.events.append((self.t, msg))
            self.event_count += 1

    # --------------------------------------------------------------- time
    def _loop(self) -> None:
        last = _real_perf()
        budget = 0.0
        while self._alive:
            now = _real_perf()
            budget = min(budget + (now - last) * self.speed, 0.5)
            last = now
            while budget >= DT:
                self.step(DT)
                budget -= DT
            _real_sleep(0.004)

    def step(self, dt: float) -> None:
        with self.lock:
            if self.paused:
                return
            self.t += dt
            px, py, pyaw = self.x, self.y, self.yaw
            if self.motion is None and self.queue:
                self.motion = self.queue.popleft()
            if self.motion is not None:
                m = self.motion
                if m.delay > 0:
                    m.delay -= dt
                elif m.step(self, dt) or m.aborted:
                    m.finished = True
                    self.motion = None
            else:
                vx, vy, w = self._trace_command(dt) if self.trace_on else self.cmd
                if vx or vy or w:
                    self._apply_body(vx * dt, vy * dt, w * dt)
            dx, dy = rot((self.x - px, self.y - py), -pyaw)
            v = (dx / dt, dy / dt, wrap180(self.yaw - pyaw) / dt)
            a = tuple((v[i] - self.vel[i]) / dt for i in range(3))
            self.acc = tuple(0.9 * self.acc[i] + 0.1 * a[i] for i in range(3))
            self.vel = v
            step_len = math.hypot(self.x - px, self.y - py)
            self.distance += step_len
            p = self.profile
            load = min(1.0, (math.hypot(v[0], v[1]) + 0.3 * abs(v[2])) / p.max_speed_cm_s)
            self.battery_pct = max(0.0, self.battery_pct - dt * 100.0 / (p.endurance_min * 60.0) * (0.4 + 0.6 * load))
            if step_len > 0 or self.yaw != pyaw:
                lx, ly = self.trail[-1]
                if math.hypot(self.x - lx, self.y - ly) > 1.0:
                    self.trail.append((self.x, self.y))
                    if len(self.trail) > 8000:
                        del self.trail[:1500]
            for i, wp in enumerate(self.layout.waypoints):
                if i not in self.visited and math.hypot(wp.x - self.x, wp.y - self.y) < 6.0:
                    self.visited.add(i)
                    self.log(f"waypoint {i + 1} reached")
            self.cv.notify_all()

    def _wait_until(self, pred: Callable[[], bool]) -> None:
        if self.realtime:
            with self.cv:
                while not pred():
                    if self._stop:
                        raise SimStopped()
                    self.cv.wait(0.05)
        else:
            guard = 0
            while not pred():
                if self._stop:
                    raise SimStopped()
                self.step(DT)
                guard += 1
                if guard > 360000:  # one simulated hour
                    raise RuntimeError("simulation guard: motion never finished")

    def sleep(self, seconds: float) -> None:
        """Simulated sleep: waits for `seconds` of simulated time."""
        if seconds <= 0:
            self.check()
            return
        target = self.t + seconds
        self._wait_until(lambda: self.t >= target - 1e-9)
        self.check()

    # ------------------------------------------------------------ geometry
    def footprint(self):
        p = self.profile
        return robot_polygon(self.x, self.y, self.yaw, p.length_cm, p.width_cm)

    def _collides(self, x, y, yaw) -> bool:
        p = self.profile
        poly = robot_polygon(x, y, yaw, p.length_cm, p.width_cm)
        for px, py in poly:
            if px < 0 or py < 0 or px > self.layout.width or py > self.layout.height:
                return True
        return any(polygons_intersect(poly, w) for w in self._wall_polys)

    def _raise_alarm(self, kind: str, msg: str) -> None:
        self.alarm = kind
        if self.t - self._alarm_logged_at > 1.0:
            self._alarm_logged_at = self.t
            self.log(msg)

    def _abort_motion(self, why: str) -> None:
        if self.motion is not None:
            self.motion.aborted = why
        self.cmd = (0.0, 0.0, 0.0)

    def _apply_pose(self, nx, ny, nyaw, check_safety: bool = False) -> bool:
        p = self.profile
        if self.battery_pct <= p.cutoff_pct:
            self._raise_alarm("low_battery", "ALARM low battery (<%.0f%%): robot stops moving" % p.cutoff_pct)
            self._abort_motion("low_battery")
            return False
        if check_safety and self.safety_switch:
            bx, by = rot((nx - self.x, ny - self.y), -self.yaw)
            if self._obstacle_blocks(bx, by):
                self._abort_motion("obstacle")
                return False
        if self._collides(nx, ny, nyaw):
            self.collided = True
            self._raise_alarm("collision", "COLLISION at (%.1f, %.1f)" % (self.x, self.y))
            self._abort_motion("collision")
            return False
        self.x, self.y, self.yaw = nx, ny, wrap180(nyaw)
        return True

    def _apply_body(self, dxb, dyb, dyaw) -> bool:
        s, r = self.profile.linear_scale, self.profile.rotation_scale
        wx, wy = rot((dxb * s, dyb * s), self.yaw)
        return self._apply_pose(self.x + wx, self.y + wy, self.yaw + dyaw * r, check_safety=bool(dxb or dyb))

    def _apply_world(self, dx, dy, dyaw) -> bool:
        s = self.profile.linear_scale
        return self._apply_pose(self.x + dx * s, self.y + dy * s, self.yaw + dyaw, check_safety=True)

    def _obstacle_blocks(self, bx: float, by: float) -> bool:
        """Safety switch: block translation toward a sensor that sees something inside its range."""
        want = []
        if bx > 1e-9:
            want.append("front")
        if bx < -1e-9:
            want.append("back")
        if by > 1e-9:
            want.append("left")
        if by < -1e-9:
            want.append("right")
        for name in want:
            d = self._us_distance(name)
            if d is not None and d < self.profile.us_range_cm:
                self._raise_alarm("obstacle", "ALARM obstacle within %.0f cm (%s): robot stops" %
                                  (self.profile.us_range_cm, name))
                return True
        return False

    # ---------------------------------------------------------- odometer
    def world_to_odom(self, x, y, yaw):
        ox, oy, oyaw = self.odom_origin
        px, py = rot((x - ox, y - oy), -oyaw)
        return px, py, wrap180(yaw - oyaw)

    def odom_to_world(self, x, y):
        ox, oy, oyaw = self.odom_origin
        wx, wy = rot((x, y), oyaw)
        return ox + wx, oy + wy

    def odometer(self):
        return self.world_to_odom(self.x, self.y, self.yaw)

    def set_odometer(self, x, y, yaw):
        oyaw = self.yaw - yaw
        rx, ry = rot((x, y), oyaw)
        self.odom_origin = (self.x - rx, self.y - ry, oyaw)

    def imu_yaw(self) -> float:
        drift = self.profile.gyro_drift_deg_s * self.t
        return wrap180(self.yaw - self.layout.start[2] + drift)

    # ------------------------------------------------------------ sensors
    def _sensor_spec(self, name: str):
        p = self.profile
        return {"front": ((p.length_cm / 2, 0.0), 0.0), "back": ((-p.length_cm / 2, 0.0), 180.0),
                "left": ((0.0, p.width_cm / 2), 90.0), "right": ((0.0, -p.width_cm / 2), -90.0)}[name]

    def _us_distance(self, name: str) -> Optional[float]:
        """Closest obstacle distance (cm) across the sensor's sector, or None if nothing within range."""
        p = self.profile
        off, base = self._sensor_spec(name)
        ox, oy = rot(off, self.yaw)
        ox, oy = self.x + ox, self.y + oy
        best = float("inf")
        n = max(1, p.us_rays)
        for k in range(n):
            da = 0.0 if n == 1 else -p.us_sector_deg / 2 + p.us_sector_deg * k / (n - 1)
            a = math.radians(self.yaw + base + da)
            dx, dy = math.cos(a), math.sin(a)
            d = ray_floor_exit(ox, oy, dx, dy, self.layout.width, self.layout.height)
            for poly in self._wall_polys:
                h = ray_polygon(ox, oy, dx, dy, poly)
                if h is not None and h < d:
                    d = h
            best = min(best, d)
        return best if best <= p.us_range_cm else None

    def ultrasonic_rays(self):
        """[(name, origin, end, reading_cm)] for drawing; `reading_cm` is the clipped sensor value."""
        p = self.profile
        out = []
        for name in ("front", "back", "left", "right"):
            off, base = self._sensor_spec(name)
            ox, oy = rot(off, self.yaw)
            ox, oy = self.x + ox, self.y + oy
            d = self._us_distance(name)
            reading = p.us_none_cm if d is None else max(p.us_min_cm, d)
            if p.sensor_noise and d is not None:
                reading = max(p.us_min_cm, reading + random.gauss(0, p.us_noise_cm))
            end_d = p.us_range_cm if d is None else d
            a = math.radians(self.yaw + base)
            out.append((name, (ox, oy), (ox + math.cos(a) * end_d, oy + math.sin(a) * end_d), reading))
        return out

    def ultrasonic(self) -> Dict[str, float]:
        k = 1.0 if self.profile.us_unit == "cm" else 10.0
        return {n: round(r * k, 2) for n, _, _, r in self.ultrasonic_rays()}

    def _visible(self, markers: List[Marker], cam_off, fov, rmin, rmax):
        cx, cy = rot(cam_off, self.yaw)
        cx, cy = self.x + cx, self.y + cy
        found = []
        for m in markers:
            dx, dy = m.x - cx, m.y - cy
            dist = math.hypot(dx, dy)
            if dist < rmin or dist > rmax:
                continue
            bx, by = rot((dx, dy), -self.yaw)
            ang = math.degrees(math.atan2(by, bx))
            if abs(ang) > fov / 2:
                continue
            ux, uy = dx / dist, dy / dist
            blocked = False
            for poly in self._wall_polys:
                h = ray_polygon(cx, cy, ux, uy, poly)
                if h is not None and 0 < h < dist:
                    blocked = True
                    break
            if not blocked:
                found.append((m, bx + cam_off[0], by + cam_off[1], dist, ang))
        found.sort(key=lambda r: r[3])
        return found

    def _arm_pixel(self, bx: float, by: float) -> Tuple[int, int]:
        p = self.profile
        depth = max(bx, 0.1)
        u = p.image_w / 2 - (by / depth) * (p.image_w / 2) / math.tan(math.radians(p.arm_cam_fov_deg / 2))
        v = p.image_h - (bx - p.arm_cam_min_cm) / (p.arm_cam_max_cm - p.arm_cam_min_cm) * p.image_h
        return int(max(0, min(p.image_w, u))), int(max(0, min(p.image_h, v)))

    def pixel_to_body(self, u: float, v: float) -> Tuple[float, float]:
        p = self.profile
        bx = p.arm_cam_min_cm + (p.image_h - v) / p.image_h * (p.arm_cam_max_cm - p.arm_cam_min_cm)
        by = (p.image_w / 2 - u) / (p.image_w / 2) * math.tan(math.radians(p.arm_cam_fov_deg / 2)) * bx
        return bx, by

    def arm_camera_objects(self) -> dict:
        """DobotLab-style result: {'count': n, 'dl_obj': [{'x','y','w','h','id'}]} (pixel boxes)."""
        p = self.profile
        found = self._visible(self.layout.objects, (0, 0), p.arm_cam_fov_deg, p.arm_cam_min_cm, p.arm_cam_max_cm)
        objs = []
        for m, bx, by, d, _ in found:
            u, v = self._arm_pixel(bx, by)
            bw = 60
            objs.append({"x": max(0, u - bw // 2), "y": max(0, v - bw // 2), "w": bw, "h": bw,
                         "id": BLOCK_IDS.get(m.color, -1)})
        return {"count": len(objs), "dl_obj": objs}

    def arm_camera_tags(self) -> dict:
        p = self.profile
        found = self._visible(self.layout.tags, (0, 0), p.arm_cam_fov_deg, p.arm_cam_min_cm, p.arm_cam_max_cm)
        tags = []
        for m, bx, by, d, ang in found:
            u, v = self._arm_pixel(bx, by)
            tags.append({"id": m.tag_id, "x": u, "y": v, "distance": round(d, 1)})
        return {"count": len(tags), "tags": tags}

    def car_camera_signs(self) -> List[dict]:
        p = self.profile
        found = self._visible(self.layout.signs, (p.length_cm / 2, 0), p.car_cam_fov_deg, 0.0,
                              min(p.car_cam_range_cm, p.sign_range_cm))
        return [{"name": m.name, "distance": round(d, 1), "angle": round(a, 1)} for m, _, _, d, a in found]

    def car_camera_objects(self) -> dict:
        signs = self.car_camera_signs()
        return {"count": len(signs), "dl_obj": [{"x": 320, "y": 240, "w": 80, "h": 80, "id": i, "name": s["name"]}
                                                for i, s in enumerate(signs)]}

    # --------------------------------------------------------- line sensor
    def _line(self):
        ln = list(self.layout.line)
        if len(ln) > 2 and math.hypot(ln[0][0] - ln[-1][0], ln[0][1] - ln[-1][1]) < 6.0:
            return ln + [ln[0]]
        return ln

    def line_angle(self):
        """(angle_deg or None, at_end) of the black line as seen by the chassis camera."""
        p = self.profile
        ln = self._line()
        if len(ln) < 2:
            return None, False
        fx, fy = rot((p.length_cm / 2, 0), self.yaw)
        front = (self.x + fx, self.y + fy)
        dist, seg, t, _ = nearest_on_polyline(front, ln)
        if dist > p.line_view_cm:
            return None, False
        target = point_ahead_on_polyline(ln, seg, t, p.line_lookahead_cm)
        end = ln[-1]
        at_end = seg == len(ln) - 2 and (t >= 0.999 or math.hypot(end[0] - front[0], end[1] - front[1]) < 6.0)
        bx, by = rot((target[0] - front[0], target[1] - front[1]), -self.yaw)
        return math.degrees(math.atan2(by, bx)), at_end

    TRACE_PERIOD = 0.05          # the line controller runs at 20 Hz, like a camera-rate loop

    def _trace_command(self, dt):
        if self.trace_speed == 0:          # official stop-sign demo pauses patrol with speed 0
            return (0.0, 0.0, 0.0)
        self._trace_clock += dt
        if self._trace_clock < self.TRACE_PERIOD:
            return self._trace_out
        period, self._trace_clock = self._trace_clock, 0.0
        ang, at_end = self.line_angle()
        if ang is None or at_end:
            if at_end and self.trace_on:
                self.log("trace: end of line reached")
                self.trace_on = False
            self._trace_out = (0.0, 0.0, 0.0)
            return self._trace_out
        kp, ki, kd = self.trace_pid
        # discrete PID per camera sample (embedded-style: no dt scaling on I or D)
        self._trace_i = max(-100, min(100, self._trace_i + ang))
        deriv = ang - self._trace_prev
        self._trace_prev = ang
        w = self.profile.trace_gain * (kp * ang + ki * self._trace_i + kd * deriv)
        w = max(-150.0, min(150.0, w))
        vx = self.trace_speed * max(0.0, math.cos(math.radians(min(abs(ang), 90.0)))) ** 2
        self._trace_out = (min(vx, self.profile.max_speed_cm_s), 0.0, w)
        return self._trace_out

    # ----------------------------------------------------------- battery
    def battery(self):
        p = self.profile
        return (p.empty_voltage + (p.full_voltage - p.empty_voltage) * self.battery_pct / 100.0, self.battery_pct)

    # ----------------------------------------------------------- commands
    def enqueue(self, motion: _Motion, wait: bool) -> dict:
        with self.lock:
            self.cmd = (0.0, 0.0, 0.0)
            self.queue.append(motion)
        self.log("queued: " + motion.label)
        if wait:
            self._wait_until(lambda: motion.finished)
            if motion.aborted == "collision" and self.raise_on_collision:
                raise SimCollision("collision during: " + motion.label)
        return {"ok": motion.aborted is None, "collision": motion.aborted == "collision",
                "aborted": motion.aborted}

    def set_continuous(self, vx, vy, w) -> dict:
        with self.lock:
            self.queue.clear()
            if self.motion is not None:
                self.motion.aborted = "cancelled"
            self.trace_on = False
            m = self.profile.max_speed_cm_s
            self.cmd = (max(-m, min(m, vx)), max(-m, min(m, vy)), w)
        return {"ok": True}

    def snapshot(self) -> dict:
        with self.lock:
            ox, oy, oyaw = self.odometer()
            volt, pct = self.battery()
            return {
                "t": self.t, "x": self.x, "y": self.y, "yaw": self.yaw,
                "odom": (ox, oy, oyaw), "vel": self.vel, "battery": (volt, pct),
                "collided": self.collided, "alarm": self.alarm, "leds": dict(self.leds),
                "motion": self.motion.label if self.motion else (
                    "line trace" if self.trace_on else ("velocity cmd" if any(self.cmd) else "idle")),
                "queued": len(self.queue), "visited": set(self.visited), "trail": list(self.trail),
                "distance": self.distance, "events": self.event_count, "arm": dict(self.arm),
                "safety": self.safety_switch,
            }
