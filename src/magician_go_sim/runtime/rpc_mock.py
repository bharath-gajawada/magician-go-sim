"""Mock of the DobotLink adapter used by MagicianGoApi (`rpc_adapter.MagicianGO.<Method>(...)`).

The DobotLab API class supplied with `--api` calls these methods by keyword. Every call costs
`profile.rpc_latency_s` of simulated time, like a real Bluetooth/USB round trip.
"""
from __future__ import annotations

import math
import random

from ..core.engine import Engine, _Arc, _GoTo, _Rel, _Rotate
from ..core.geometry import rot


class _GoNamespace:
    def __init__(self, eng: Engine):
        self.e = eng

    # ---- plumbing
    def _enter(self, name: str, **kw):
        e = self.e
        args = ", ".join(f"{k}={v}" for k, v in kw.items())
        e.log(f"{name}({args})")
        if not isinstance(kw.get("portName", ""), str):
            e.log("WARNING: portName is not a string - construct MagicianGoApi(adapter, port_name=...)")
        e.sleep(e.profile.rpc_latency_s)

    def _noise(self, v, sigma):
        return v + random.gauss(0, sigma) if self.e.profile.sensor_noise else v

    # ---- motion
    def SetRunningMode(self, portName=None, runningMode=0):
        self._enter("SetRunningMode", runningMode=runningMode)
        self.e.running_mode = runningMode
        return {"ok": True}

    def SetMoveSpeedDirect(self, portName=None, dir=1, speed=0):
        self._enter("SetMoveSpeedDirect", dir=dir, speed=speed)
        unit = self.e.profile.direction_map.get(int(dir))
        if unit is None:
            self.e.log(f"WARNING: unknown direction code {dir}; stopping")
            unit = (0, 0, 0)
        return self.e.set_continuous(unit[0] * speed, unit[1] * speed, unit[2] * speed)

    def SetMoveSpeed(self, portName=None, x=0, y=0, r=0):
        self._enter("SetMoveSpeed", x=x, y=y, r=r)
        return self.e.set_continuous(x, y, r)

    def SetRotate(self, portName=None, r=0, Vr=0, isQueued=True, isWaitForFinish=True, timeout=None):
        self._enter("SetRotate", r=r, Vr=Vr)
        return self.e.enqueue(_Rotate(r, Vr, self.e.profile), isWaitForFinish)

    def SetMoveDist(self, portName=None, x=0, y=0, Vx=0, Vy=0, isQueued=True, isWaitForFinish=True, timeout=None):
        self._enter("SetMoveDist", x=x, y=y, Vx=Vx, Vy=Vy)
        return self.e.enqueue(_Rel(x, y, Vx, Vy, self.e.profile), isWaitForFinish)

    def SetMovePos(self, portName=None, x=0, y=0, s=0, isQueued=True, isWaitForFinish=True, timeout=None):
        self._enter("SetMovePos", x=x, y=y, s=s)
        wx, wy = self.e.odom_to_world(x, y)
        return self.e.enqueue(_GoTo(wx, wy, s, self.e.profile, f"move pos odom({x:g}, {y:g})"), isWaitForFinish)

    def SetArcRad(self, portName=None, velocity=0, radius=0, angle=0, mode=0, isQueued=True,
                  isWaitForFinish=True, timeout=None):
        self._enter("SetArcRad", velocity=velocity, radius=radius, angle=angle, mode=mode)
        if radius <= 0 or velocity == 0:
            self.e.log("WARNING: arc needs radius > 0 and velocity != 0; ignored")
            return {"ok": False}
        return self._arc((0.0, radius if mode == 0 else -radius), velocity, angle, mode, isWaitForFinish,
                         "arc r=%g" % radius)

    def SetArcCent(self, portName=None, velocity=0, x=0, y=0, angle=0, mode=0, isQueued=True,
                   isWaitForFinish=True, timeout=None):
        self._enter("SetArcCent", velocity=velocity, x=x, y=y, angle=angle, mode=mode)
        if math.hypot(x, y) < 0.1 or velocity == 0:
            self.e.log("WARNING: arc centre too close to robot or zero velocity; ignored")
            return {"ok": False}
        return self._arc((x, y), velocity, angle, mode, isWaitForFinish, "arc about (%g, %g)" % (x, y))

    def _arc(self, centre_body, velocity, angle, mode, wait, label):
        e = self.e
        cx, cy = rot(centre_body, e.yaw)
        sign = (1.0 if mode == 0 else -1.0) * (1.0 if velocity > 0 else -1.0)
        return e.enqueue(_Arc(e.x + cx, e.y + cy, math.hypot(*centre_body), velocity, sign * abs(angle),
                              e.profile, label), wait)

    def SetCoordClosedLoop(self, portName=None, isEnable=False, angle=0):
        self._enter("SetCoordClosedLoop", isEnable=isEnable, angle=angle)
        self.e.closed_loop = (bool(isEnable), angle)
        return {"ok": True}

    def SetIncrementClosedLoop(self, portName=None, x=0, y=0, angle=0, isQueued=True, isWaitForFinish=True,
                               timeout=None):
        self._enter("SetIncrementClosedLoop", x=x, y=y, angle=angle)
        p = self.e.profile
        res = self.e.enqueue(_Rel(x, y, p.default_linear_cm_s, p.default_linear_cm_s, p), bool(angle) or isWaitForFinish)
        if angle:
            res = self.e.enqueue(_Rotate(angle, p.default_angular_deg_s, p), isWaitForFinish)
        return res

    # ---- indicators
    def SetLightRGB(self, portName=None, number=5, effect=0, r=0, g=0, b=0, cycle=0, counts=0):
        self._enter("SetLightRGB", number=number, effect=effect, r=r, g=g, b=b)
        for n in ((1, 2, 3, 4) if number == 5 else (number,)):
            if n in self.e.leds:
                self.e.leds[n] = (int(r), int(g), int(b), str(effect))
        return {"ok": True}

    def SetBuzzerSound(self, portName=None, index=0, tone=0, beat=0):
        self._enter("SetBuzzerSound", index=index, tone=tone, beat=beat)
        self.e.buzzer.append((self.e.t, index, tone, beat))
        return {"ok": True}

    # ---- sensors
    def GetUltrasoundData(self, portName=None):
        self._enter("GetUltrasoundData")
        with self.e.lock:
            return self.e.ultrasonic()

    def SetSpeedometer(self, portName=None, x=0, y=0, yaw=0):
        self._enter("SetSpeedometer", x=x, y=y, yaw=yaw)
        self.e.set_odometer(x, y, yaw)
        return {"ok": True}

    def GetSpeedometer(self, portName=None):
        self._enter("GetSpeedometer")
        x, y, yaw = self.e.odometer()
        return {"x": x, "y": y, "yaw": yaw}

    def GetBatteryVoltage(self, portName=None):
        self._enter("GetBatteryVoltage")
        v, p = self.e.battery()
        return {"powerVoltage": v, "powerPercentage": p}

    def GetImuAngle(self, portName=None):
        self._enter("GetImuAngle")
        j = 0.05 if self.e.profile.sensor_noise else 0.0
        return {"yaw": self.e.imu_yaw(), "roll": self._noise(0.0, j), "pitch": self._noise(0.0, j)}

    def GetImuSpeed(self, portName=None):
        self._enter("GetImuSpeed")
        ax, ay, _ = self.e.acc
        return {"ax": ax / 100.0, "ay": ay / 100.0, "az": 9.81, "gx": 0.0, "gy": 0.0, "gz": self.e.vel[2]}

    # ---- line trace
    def SetTraceLoop(self, portName=None, enable=False):
        self._enter("SetTraceLoop", enable=enable)
        return {"ok": True}

    def SetTraceAuto(self, portName=None, isTrace=False):
        self._enter("SetTraceAuto", isTrace=bool(isTrace))
        with self.e.lock:
            if isTrace:
                self.e.queue.clear()
                self.e.cmd = (0.0, 0.0, 0.0)
                self.e._trace_i = self.e._trace_prev = 0.0
                self.e._trace_clock = 0.0
                self.e._trace_out = (0.0, 0.0, 0.0)
            self.e.trace_on = bool(isTrace)
        return {"ok": True}

    def SetTraceSpeed(self, portName=None, speed=0):
        self._enter("SetTraceSpeed", speed=speed)
        self.e.trace_speed = abs(speed)          # speed 0 pauses patrol (official stop-sign demo)
        return {"ok": True}

    def SetTracePid(self, portName=None, p=0, i=0, d=0):
        self._enter("SetTracePid", p=p, i=i, d=d)
        self.e.trace_pid = (p, i, d)
        return {"ok": True}

    def GetCarCameraAngle(self, portName=None):
        self._enter("GetCarCameraAngle")
        with self.e.lock:
            ang, _ = self.e.line_angle()
        return {"angle": 0.0 if ang is None else ang}

    # ---- cameras
    def GetArmCameraObj(self, portName=None):
        self._enter("GetArmCameraObj")
        with self.e.lock:
            return self.e.arm_camera_objects()

    def GetCarCameraObj(self, portName=None):
        self._enter("GetCarCameraObj")
        with self.e.lock:
            return self.e.car_camera_objects()

    def GetArmCameraTag(self, portName=None):
        self._enter("GetArmCameraTag")
        with self.e.lock:
            return self.e.arm_camera_tags()


class RpcAdapter:
    """Stand-in for the DobotLink rpc_adapter: exposes `.MagicianGO`."""

    def __init__(self, eng: Engine):
        self.MagicianGO = _GoNamespace(eng)
