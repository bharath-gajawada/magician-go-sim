# Further plans

These are ideas, not release commitments.

## Simulation and interface

- **Robot visualization:** Refine the 2.5D Magician Go illustration while keeping the arena's top-down editing and accurate collision footprint.
- **Simulation fidelity:** Improve arm, camera, and sensor models as reliable specifications or measurements become available.
- **Script debugging:** Explore step-through execution and clearer links between script lines and simulated actions.

## Programming workflow

- **No-code programming:** Explore recording meaningful virtual driving actions and exporting them as API-based scripts. Add blocks for conditions, loops, and sensor-driven behavior rather than trying to infer those rules from a single recording.

## Robot support

- **Other robots:** Add a robot only after defining its API adapter, motion and sensor model, units, and calibration profile. Separate robot-specific code generation from the simulator core.
- **Hardware-in-the-loop:** Investigate an optional real-robot adapter for controlled testing, separate from the default simulator workflow and designed with robot safety in mind.