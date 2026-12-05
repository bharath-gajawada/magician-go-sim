"""Script-side helper objects that DobotLab provides next to `go`: `beta_go` (chassis helpers) and `m_lite`
(Magician Lite arm).  Only the calls seen in Dobot's official demo scripts are modelled; anything else logs a
warning and does nothing (set `strict=True` to raise instead).  These are approximations: the arm and the
parking / grabbing routines are *not* physically simulated, they only take time and update state.
"""
from __future__ import annotations

import math
from typing import Iterable

from ..core.engine import Engine, _GoTo


class _Base:
    _name = "helper"
    strict = False

    def __init__(self, eng: Engine):
        self._e = eng

    def _enter(self, call: str, **kw):
        args = ", ".join(f"{k}={v}" for k, v in kw.items())
        self._e.log(f"{self._name}.{call}({args})")
        self._e.sleep(self._e.profile.rpc_latency_s)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        if self.strict:
            raise AttributeError(f"{self._name}.{name} is not simulated")

        def _unsupported(*a, **k):
            self._e.log(f"WARNING: {self._name}.{name} is not simulated - ignored")
            self._e.sleep(self._e.profile.rpc_latency_s)
            return None

        return _unsupported


class BetaGo(_Base):
    """`beta_go` in DobotLab scripts."""
    _name = "beta_go"
    ARM_MOVE_S = 1.0            # [assumed] time for an arm preset move

    def set_ptp_car(self):
        self._enter("set_ptp_car")
        self._e.sleep(self.ARM_MOVE_S)
        self._e.arm["pose"] = "car"

    def set_ptp_floor(self):
        self._enter("set_ptp_floor")
        self._e.sleep(self.ARM_MOVE_S)
        self._e.arm["pose"] = "floor"

    def set_arm_camera_model(self, index=0):
        self._enter("set_arm_camera_model", index=index)
        self._e.arm["cam_mode"] = index          # 1 = blocks, 3 = express boxes (official demos)

    def car_camera_is_detected(self, sign_name=""):
        self._enter("car_camera_is_detected", sign_name=sign_name)
        with self._e.lock:
            return any(s["name"] == sign_name for s in self._e.car_camera_signs())

    def imgxy_to_armxy(self, x, y, z=0):
        """Image pixel -> arm coordinates (mm). Placeholder mapping: arm base 10 cm behind chassis centre."""
        self._enter("imgxy_to_armxy", x=x, y=y, z=z)
        bx, by = self._e.pixel_to_body(x, y)
        return (bx + 10.0) * 10.0, by * 10.0

    def stop_point(self, point=(0, 0), scope=20, err=2):
        """Stop at an odometer point. If line tracing is on, keep patrolling until within `scope` cm of the
        point, then stop and creep to within `err` cm. [approximation of Dobot's routine]"""
        self._enter("stop_point", point=list(point), scope=scope, err=err)
        e = self._e
        px, py = point

        def dist():
            ox, oy, _ = e.odometer()
            return math.hypot(px - ox, py - oy)

        if e.trace_on:
            e._wait_until(lambda: dist() <= scope or not e.trace_on)
            e.set_continuous(0, 0, 0)
        if dist() > err:
            wx, wy = e.odom_to_world(px, py)
            e.enqueue(_GoTo(wx, wy, e.profile.default_linear_cm_s, e.profile, "stop_point creep"), True)

    def _timed(self, call, seconds, **kw):
        self._enter(call, **kw)
        self._e.log(f"NOTE: beta_go.{call} is not simulated physically; waiting {seconds:g} s")
        self._e.sleep(seconds)

    def into_park_space(self, garage_class=0):
        self._timed("into_park_space", 4.0, garage_class=garage_class)

    def out_park_space(self, garage_class=0):
        self._timed("out_park_space", 4.0, garage_class=garage_class)

    def grab_obj_floortocar(self, object_class=0):
        self._timed("grab_obj_floortocar", 8.0, object_class=object_class)

    def grab_obj_cartofloor(self, object_class=0):
        self._timed("grab_obj_cartofloor", 8.0, object_class=object_class)


class MLite(_Base):
    """`m_lite` (Magician Lite arm) in DobotLab scripts."""
    _name = "m_lite"
    ARM_SPEED_MM_S = 150.0      # [assumed]

    def set_ptpcmd(self, ptp_mode=1, x=0.0, y=0.0, z=0.0, r=0.0, *args, **kwargs):
        self._enter("set_ptpcmd", mode=ptp_mode, x=x, y=y, z=z, r=r)
        a = self._e.arm
        dist = math.sqrt((x - a["x"]) ** 2 + (y - a["y"]) ** 2 + (z - a["z"]) ** 2)
        self._e.sleep(max(0.2, dist / self.ARM_SPEED_MM_S))
        a.update(x=x, y=y, z=z, r=r, pose="custom")

    def set_endeffector_suctioncup(self, enable=True, on=True):
        self._enter("set_endeffector_suctioncup", enable=enable, on=on)
        self._e.arm["suction"] = bool(enable and on)
        self._e.sleep(0.1)

    def set_endeffector_gripper(self, enable=True, on=True):
        self._enter("set_endeffector_gripper", enable=enable, on=on)
        self._e.arm["grip"] = bool(enable and on)
        self._e.sleep(0.2)

    def set_home_cmd(self, *args, **kwargs):
        self._enter("set_home_cmd")
        self._e.sleep(3.0)
        self._e.arm.update(x=200.0, y=0.0, z=100.0, r=0.0, pose="home")

    def get_pose(self):
        self._enter("get_pose")
        a = self._e.arm
        return {"x": a["x"], "y": a["y"], "z": a["z"], "r": a["r"]}
