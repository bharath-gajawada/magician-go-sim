# Validation scripts

Scripts `V01`–`V16` run **unchanged** on a real Magician Go (DobotLab ▸ Python Lab) and in the simulator. They print
`RESULT <name> <value>` lines so the two can be compared.

```bash
go-sim validate --api PATH_TO_MAGICIANGO_PY   # 1. simulate -> results/sim/
# 2. run each script on the robot, save its console output as results/real/<script name>.txt
go-sim compare           # 3. compare
```
Full instructions: [../docs/validation.md](../docs/validation.md). Read each script's header (free space, set-up, safety) first.
