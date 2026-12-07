# Validation scripts

The `V01`–`V16` scripts compare selected simulator results with results from a real Magician Go. They print
`RESULT <name> <value>` lines for comparison.

## Run the comparison

1. **Simulate the scripts** (requires a local DobotLab API file):

   ```bash
   go-sim validate --api PATH_TO_MAGICIANGO_PY
   ```

   Simulator output is written to `results/sim/`.

2. **Run on the robot.** Open each `V*.py` script in DobotLab ▸ Python Lab. Follow the setup and safety notes at the top
   of the script, then save its console output as `results/real/<script name>.txt`.

3. **Compare results:**

   ```bash
   go-sim compare
   ```

Read [the validation guide](../docs/validation.md) for tolerances, calibration, and details of each test. Keep a hand
near the emergency stop when testing on hardware. Real-robot output files are ignored by Git by default; see
[results/real](results/real/README.md) for the expected file names.
