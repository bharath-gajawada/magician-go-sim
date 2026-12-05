# Validating against the real robot

The goal: the same script should print (nearly) the same results on the Magician Go and in the simulator.
The `validation/` folder makes that measurable.

## What is in `validation/`
| File | Purpose |
|---|---|
| `V01_…` – `V16_…` `.py` | 16 scripts using **only** what DobotLab provides (`go`, `beta_go`, `time`). Paste them into Python Lab as they are |
| `tolerances.json` | how close two numbers must be to count as "the same" (by result-name prefix) |
| `results/sim/` | simulator output, written by `go-sim validate` |
| `results/real/` | **you** put the real robot's console output here |

Every script prints lines of the form `RESULT <name> <value>`, e.g. `RESULT odom_x_after_fwd 50.0`.
The header of each script says how much free floor it needs and what to set up (a wall 20 cm ahead, a black line, a sign…).
**Read the header before you run a script on the robot, and keep a hand near the emergency stop.**

## Workflow
1. **Simulate.**  `go-sim validate --api PATH_TO_MAGICIANGO_PY`  → writes `validation/results/sim/<script>.txt`
2. **Run on the robot.** Open a script in DobotLab ▸ Python Lab, set up the floor as the header says, run it, copy the
   console output into `validation/results/real/<same script name>.txt` (for example `V02_forward_back.txt`).
   Optional: add measured values by hand, such as `RESULT measured_forward_cm 49.2` after using a tape measure.
3. **Compare.**  `go-sim compare`

```
script                     result                         real        sim    delta    tol  status
V02_forward_back           odom_x_after_fwd              52.50      50.00     2.50   2.00  DIFF
V04_rotation               yaw_odom_after_90             85.50      90.00    -4.50   3.00  DIFF
…
Suggested profile values (paste into your profile JSON, then re-run `go-sim validate --api PATH_TO_MAGICIANGO_PY`):
{ "linear_scale": 1.05, "rotation_scale": 0.95 }
```
4. **Calibrate.** Copy `profiles/default.json` to `profiles/my_robot.json`, apply the suggested values, then
   `go-sim validate --profile profiles/my_robot.json --api PATH_TO_MAGICIANGO_PY` and `go-sim compare` again. Repeat until the table is mostly `ok`.
   Use the profile in the window with **Robot ▸ Load robot profile…** or `go-sim gui --profile profiles/my_robot.json --api PATH_TO_MAGICIANGO_PY`.

## What each script checks
| Script | Compares |
|---|---|
| V01 | odometer reset, battery and IMU reads at rest |
| V02 / V03 | straight, sideways and diagonal distance; time taken |
| V04 | rotation (odometer yaw vs IMU yaw), rotation time |
| V05 / V06 | closing error of a square; `set_move_pos` accuracy |
| V07 | continuous velocity commands with `time.sleep` |
| V08 | arcs by radius and by centre |
| V09 / V10 | ultrasonic readings at a known distance; stopping distance from a wall |
| V11 | IMU drift and gyro while turning |
| V12 | battery readings after driving |
| V13 | LEDs and buzzer (visual) |
| V14 | automatic line tracing |
| V15 | sign and block detection |
| V16 | time cost of API calls and of a move |

## Reading the result
- `ok` = within the tolerance in `tolerances.json`. Tighten or loosen that file to match your needs.
- A difference in **odometer** values usually points at `linear_scale` / `rotation_scale`.
- A difference in **time_** values points at speed ramps and call latency (`rpc_latency_s`, `command_latency_s`).
- A difference in **us_** values means the sensor model (range, none-value, noise) differs: edit `us_*` in the profile.
- Results the simulator cannot know (battery curve, line-trace quality) are listed for information; tune `endurance_min`,
  `full_voltage`/`empty_voltage` and `trace_gain` if they matter to you.
