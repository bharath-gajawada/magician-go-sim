# Getting started

## Install
```bash
pip install -e .              # from the repository root
pip install -e ".[images]"    # optional: Pillow, needed only for background floor-plan images
```
Python 3.9 or newer with Tk. On Debian/Ubuntu: `sudo apt install python3-tk`. The simulator itself has no other dependencies.

The DobotLab `MagicianGo.py` API source is not bundled. To run scripts, supply a local copy:

```bash
go-sim gui --api PATH_TO_MAGICIANGO_PY
go-sim run examples/01_square.py --api PATH_TO_MAGICIANGO_PY
```

## The window
| Area | What it does |
|---|---|
| Left | layout tools, *Next item* options, **Properties** of the selected item (or the floor) |
| Centre | the arena. Scroll = zoom, right/middle drag = pan, `F` = fit |
| Right | script editor, Run / Pause / Stop / Reset, speed, simulation options, robot state, console |
| Menus | File (templates, open/save, background), Edit (undo/redo), Script (examples), Robot (profiles) |

## Run a script
1. Pick a layout: **File ▸ New from template** or **File ▸ Open layout…**.
2. Type or paste a script, or choose one from **Script ▸ Examples / Validation scripts**. A script whose first lines contain
   `# layout: layouts/room.json` loads that layout automatically.
3. **Run (F5)**. The console shows your `print()` output (blue) and every API call (grey). Collisions and alarms appear in red.

Tick **Safety switch** to make the robot stop when something is within 30 cm, like the real obstacle-avoidance
switch. Tick **Stop script on collision** to end the script as soon as the chassis hits a wall.

## Command line
```bash
go-sim gui [--layout FILE] [--script FILE] [--profile FILE] [--api FILE]
go-sim run SCRIPT [--layout FILE] [--profile FILE] [--api FILE] [--stop-on-collision]
go-sim validate [V02 V04 ...] [--api FILE]  # run validation scripts in the simulator
go-sim compare                         # compare with real-robot results (see validation.md)
go-sim templates [--export DIR]        # list / export layout templates
```
`go-sim run` is deterministic and does not wait in real time, so a 5-minute script finishes in a moment.
