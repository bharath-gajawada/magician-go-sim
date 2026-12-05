# Assumptions and limits

The simulator follows published Dobot information where it exists. Everything else is an assumption, listed here so you can
check it against your robot (V-scripts in [validation.md](validation.md) are designed to do exactly that).

## Official (stated in Dobot's Magician Go User Guide V1.0)
- Chassis 463 × 289 × 124 mm; maximum speed 1 m/s; battery up to 150 min; low-battery warning below 10 %, motion stops below 5 %.
- Ultrasonic: **30 cm** detection range, **60°** scanning sector; with the safety switch on the robot stops moving toward an obstacle.
- Scripts use the objects `go`, `beta_go` and `m_lite`; the call names and the `dl_obj` result format come from the guide's demos.
- Dobot's robot-city map is 328 × 235 cm; signs used in the demos are `stop`, `wh`, `apt`, `spm`.

## Inferred (strong hints, not stated outright)
- Distances are in **cm** and speeds in **cm/s** (example in a Dobot manual: "run 30 cm at 50 cm/s"; odometer points like
  `[250, 50]` on a 328 cm wide map). Angles in degrees, **counter-clockwise positive** (confirmed on hardware by the `dobotkit` project).
- Ultrasonic values are reported in cm.
- 12 V battery pack.

## Assumed (calibrate!)
- Which chassis side is the "length" (463 mm assumed along the heading).
- What the ultrasonic sensor reports when nothing is in range (assumed: the 30 cm limit).
- Default speeds when a command gives 0; direction codes of `set_move_speed_direct`; arc `mode` 0 = centre on the left.
- Camera fields of view and ranges; arm-camera image size (640 × 480) and pixel mapping; sign recognition range.
- Sign-facing direction is displayed in the layout but does not affect camera detection.
- Battery voltage curve and drain; speed ramps (none) and call latency (20 ms).
- Line-follower steering gain and the meaning of `set_trace_pid` values.
- Power-on state of the safety switch (assumed off; tick it in the window).
- Odometer = ideal pose. A real odometer reads wheel motion, so it keeps counting if the wheels slip against a wall.

## Not simulated
- Arm kinematics, suction/gripper physics, parking (`into_park_space`…) and grabbing (`grab_obj_*`): they take time and
  change state only.
- Wheel slip, uneven floors, Bluetooth drop-outs, lighting and camera image processing.
- DobotLab features outside `go` / `beta_go` / `m_lite` (Blockly, the car control panel, other robots).
- Firmware quirks: `dobotkit` reports that the firmware's closed-loop commands can hang; the simulator will not.

## What "same result" can mean
| Level | Status |
|---|---|
| Supported API calls run | **Available**; helper calls and physical behavior may be approximated |
| Script branches based on sensor results | **Not guaranteed**; sensor and camera outputs are approximate |
| Numbers within a few percent (distance, angle, time) | **After calibration** with the validation scripts |
| Exact sensor values and camera outputs | **Not guaranteed** – depends on the real device's behaviour |
