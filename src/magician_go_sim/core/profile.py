"""Robot profile: chassis, sensors, behaviour and calibration knobs.

Each field is tagged with how well it is known:
  [official]  stated in the Dobot Magician Go User Guide V1.0 (2021-09-14)
  [inferred]  deduced from official example scripts / manuals
  [assumed]   a guess - calibrate against your robot (see docs/calibration.md)

Units: centimetres, seconds, degrees. Profiles load from / save to JSON (profiles/default.json).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from typing import Dict, Tuple


@dataclass
class Profile:
    # ---- chassis
    length_cm: float = 46.3          # [official] 463 mm; which axis is "length" is [assumed]: along x (forward)
    width_cm: float = 28.9           # [official] 289 mm
    max_speed_cm_s: float = 100.0    # [official] maximum speed 1 m/s
    default_linear_cm_s: float = 20.0   # [assumed] used when a command passes speed 0 (official demos use 20)
    default_angular_deg_s: float = 40.0  # [assumed] official demos use Vr=40

    # ---- ultrasonic (4 sensors: front / back / left / right)
    us_range_cm: float = 30.0        # [official] detection range 30 cm
    us_sector_deg: float = 60.0      # [official] scanning sector 60 deg
    us_min_cm: float = 2.0           # [assumed] blind zone
    us_none_cm: float = 30.0         # [assumed] value reported when nothing is in range (real value unknown)
    us_rays: int = 9                 # simulation detail: rays cast across the sector
    us_unit: str = "cm"              # [inferred] readings in cm ("cm" or "mm")

    # ---- cameras
    car_cam_fov_deg: float = 60.0    # [assumed]
    car_cam_range_cm: float = 60.0   # [assumed] chassis camera range; sign detection is also limited by sign_range_cm
    sign_range_cm: float = 50.0      # [assumed] max distance at which a sign is recognised
    arm_cam_fov_deg: float = 50.0    # [assumed]
    arm_cam_min_cm: float = 10.0     # [assumed]
    arm_cam_max_cm: float = 45.0     # [assumed]
    image_w: int = 640               # [assumed] arm camera image size used for dl_obj x/y/w/h
    image_h: int = 480
    line_lookahead_cm: float = 15.0  # simulation detail for the line follower
    line_view_cm: float = 25.0       # line must be this close to the camera to be seen
    trace_gain: float = 4.0          # [assumed] deg/s of turn per (PID unit * degree of line error)

    # ---- battery
    full_voltage: float = 12.6       # [inferred] 12 V pack (3S Li-ion): 4.2 V per cell
    empty_voltage: float = 9.9       # [assumed]
    endurance_min: float = 150.0     # [official] up to 150 min (line tracking + arm movement)
    low_battery_pct: float = 10.0    # [official] red blink below 10 %
    cutoff_pct: float = 5.0          # [official] below 5 % the robot stops moving

    # ---- behaviour
    safety_switch: bool = False      # [official] ultrasonic obstacle stop; power-on default is [unknown]
    direction_map: Dict[int, Tuple[float, float, float]] = field(default_factory=lambda: {
        1: (1, 0, 0), 2: (-1, 0, 0), 3: (0, 1, 0), 4: (0, -1, 0), 5: (0, 0, 1), 6: (0, 0, -1)})  # [assumed]
    # ---- calibration (nominal = 1 / 0; fill in from real measurements)
    linear_scale: float = 1.0        # actual distance / commanded distance
    rotation_scale: float = 1.0      # actual angle / commanded angle
    command_latency_s: float = 0.0   # extra delay before a queued motion starts
    rpc_latency_s: float = 0.02      # [assumed] simulated time cost of every API call (Bluetooth/USB round trip)
    sensor_noise: bool = False       # add Gaussian noise to sensors
    us_noise_cm: float = 0.3         # std-dev of ultrasonic noise when sensor_noise is on
    gyro_drift_deg_s: float = 0.0    # IMU yaw drift

    # ------------------------------------------------------------------ IO
    def to_dict(self) -> dict:
        d = asdict(self)
        d["direction_map"] = {str(k): list(v) for k, v in self.direction_map.items()}
        return d

    @staticmethod
    def from_dict(d: dict) -> "Profile":
        known = {f.name for f in fields(Profile)}
        kw = {k: v for k, v in d.items() if k in known and k != "direction_map"}
        p = Profile(**kw)
        if "direction_map" in d:
            p.direction_map = {int(k): tuple(v) for k, v in d["direction_map"].items()}
        return p

    @staticmethod
    def load(path: str) -> "Profile":
        with open(path, "r", encoding="utf-8") as f:
            return Profile.from_dict(json.load(f))

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)
