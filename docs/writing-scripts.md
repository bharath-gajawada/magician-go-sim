# Writing scripts

A script is exactly what you would paste into DobotLab's **Python Lab** for a Magician Go. The simulator pre-defines the
same names DobotLab does:

| Name | What it is |
|---|---|
| `go` | the chassis API – a local `MagicianGoApi` class supplied with `--api` (`set_move_dist`, `get_ultrasonic_data`, …) |
| `beta_go` | Dobot's chassis helpers (`set_ptp_car`, `car_camera_is_detected`, `stop_point`, …) – *approximated* |
| `m_lite` | the Magician Lite arm (`set_ptpcmd`, `set_endeffector_suctioncup`, …) – *approximated* |
| `time`, `math`, `random`, `randint` | standard modules. `time.sleep/time/monotonic` use **simulated** time |

Lines such as `import time`, `from time import sleep` and `from random import randint` work. Dobot-specific imports
(`apiscript`, `betagoscript`, `dobotlab`, `dobot_api`, `magician_go`, …) resolve to the same objects. If your DobotLab
scripts import another name, run with `go-sim run --shim NAME` (or add it to `SHIM_MODULES` in `runtime/runner.py`).

## Units and conventions
| Quantity | Unit | Notes |
|---|---|---|
| distance, position, odometer, ultrasonic | **cm** | odometer origin = pose at the last `set_odometer_data(0,0,0)` (or power-on) |
| speed | cm/s | max 100 (1 m/s) |
| angle, yaw | degrees | **counter-clockwise positive**; `yaw` in (-180, 180] |
| angular speed | deg/s | |

## Supported `go` calls
The supported `MagicianGoApi` methods run against the simulator when the API source is supplied with `--api`:

| Group | Methods |
|---|---|
| Motion | `set_move_dist`, `set_move_pos`, `set_rotate`, `set_arc_rad`, `set_arc_cent`, `set_increment_closed_loop`, `set_coord_closed_loop` |
| Velocity | `set_move_speed`, `set_move_speed_direct`, `set_running_mode` |
| Odometer | `get_odometer_data`, `set_odometer_data` |
| Distance | `get_ultrasonic_data` (front/back/left/right, 30 cm range, 60° sector) |
| Inertial / power | `get_imu_angle`, `get_imu_speed`, `get_power_voltage` |
| Line tracing | `set_auto_trace`, `set_trace_speed`, `set_trace_pid`, `get_trace_angle` |
| Cameras | `get_arm_camera_obj` (`{"count", "dl_obj": [{"x","y","w","h","id"}]}`), `get_car_camera_obj`, `get_arm_camera_tag` |
| Indicators | `set_rgb_light`, `set_buzzer_sound` |

Every call takes a little simulated time (`rpc_latency_s`, default 20 ms), like a real Bluetooth/USB round trip.
Blocking motion calls return `{"ok": ..., "collision": ..., "aborted": ...}`.

Scripts run as regular Python with the current user's permissions; the runner is not a security sandbox. Run only trusted scripts. Stop is cooperative and may not interrupt a tight loop that makes no simulator calls.

## `beta_go` and `m_lite`
Modelled from Dobot's official demo scripts. They take time and update state but do **not** physically simulate the arm,
the parking routines or the grabbing routines:

`beta_go`: `set_ptp_car`, `set_ptp_floor`, `set_arm_camera_model`, `car_camera_is_detected(sign_name)`, `imgxy_to_armxy`,
`stop_point`, `into_park_space`, `out_park_space`, `grab_obj_floortocar`, `grab_obj_cartofloor`.
`m_lite`: `set_ptpcmd`, `set_endeffector_suctioncup`, `set_endeffector_gripper`, `set_home_cmd`, `get_pose`.

Any other `beta_go.*` / `m_lite.*` call logs `WARNING: ... is not simulated` and does nothing. Code depending on that call's hardware effect or return value may behave differently.
A call that does not exist on `go` raises an error with the script line number, exactly like on the robot.

## Reality checks the simulator performs
- walls and the floor edge stop the chassis (`collision` flag, red outline, optional "stop script on collision");
- the **safety switch** (optional) stops motion toward anything within 30 cm and raises an alarm;
- the battery drains with use; below 10 % a warning is logged and below 5 % the robot stops moving;
- signs, blocks and tags are seen only inside the camera's field of view and are hidden by walls. Sign facing is visual only; detection does not check which way a sign faces.

See [assumptions.md](assumptions.md) for exactly what is official and what is a guess.
