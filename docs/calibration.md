# Calibration profile

A **profile** (`profiles/*.json`) holds every number the simulator uses for the robot. `profiles/default.json` is the
nominal Magician Go. Copy it, edit your copy, and load it with `--profile` or **Robot ▸ Load robot profile…**.

| Field | Default | Meaning |
|---|---|---|
| `length_cm`, `width_cm` | 46.3, 28.9 | chassis footprint (official: 463 × 289 mm) |
| `max_speed_cm_s` | 100 | speed limit (official: 1 m/s) |
| `default_linear_cm_s`, `default_angular_deg_s` | 20, 40 | used when a command gives speed 0 |
| `us_range_cm`, `us_sector_deg` | 30, 60 | ultrasonic range and cone (official) |
| `us_none_cm` | 30 | reading when nothing is in range (**unknown on the real robot** – check with V09) |
| `us_unit` | cm | `"cm"` or `"mm"` |
| `car_cam_fov_deg`, `car_cam_range_cm` | 60°, 60 cm | chassis camera view; range also limits sign detection |
| `sign_range_cm` | 50 cm | maximum sign-recognition distance |
| `arm_cam_*` | see file | arm-camera field of view and range (assumed) |
| `full_voltage`, `empty_voltage`, `endurance_min` | 12.6, 9.9, 150 | battery model |
| `safety_switch` | false | start with the obstacle-stop switch on |
| `direction_map` | 1-6 | codes for `set_move_speed_direct` (assumed) |
| `linear_scale` | 1.0 | simulated distance ÷ commanded distance |
| `rotation_scale` | 1.0 | simulated angle ÷ commanded angle |
| `command_latency_s` | 0 | delay before a queued motion starts |
| `rpc_latency_s` | 0.02 | simulated time per API call |
| `sensor_noise`, `us_noise_cm`, `gyro_drift_deg_s` | off | noise and drift for stress-testing scripts |
| `trace_gain` | 4 | line-follower gain (how hard `set_trace_pid` values steer) |

`go-sim compare` suggests values for `linear_scale`, `rotation_scale` and `rpc_latency_s` automatically; the rest you tune by
hand. The in-source comments in `src/magician_go_sim/core/profile.py` tag every field as **official**, **inferred** or **assumed**.
