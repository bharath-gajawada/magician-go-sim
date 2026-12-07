# Magician Go Simulator

Simulate DobotLab Python Lab scripts for the Dobot Magician Go in a virtual arena, without connecting a robot. The simulator models chassis motion and selected sensors; arm movement and some helper APIs are approximations.

![status: beta](https://img.shields.io/badge/status-beta-orange) ![python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![license MIT](https://img.shields.io/badge/license-MIT-green)

## What you need

- Python 3.9 or newer with Tk installed.
- A local DobotLab `MagicianGo.py` file to execute scripts that use the robot API. This source is not bundled.

The **API** is the set of functions a program uses to request robot actions or read sensors. In this project, the supplied Python file defines Dobot's `MagicianGoApi` class and functions such as `set_move_dist` and `get_ultrasonic_data`. The simulator uses that interface to run compatible scripts against its virtual robot; supplying the file does not connect to or control a physical robot.

## Open the GUI

From the repository folder, install the project and launch the simulator:

```bash
python -m pip install -e .
go-sim gui --api PATH_TO_MAGICIANGO_PY
```

On Debian or Ubuntu, install Tk first with `sudo apt install python3-tk`. For optional background floor-plan images, install Pillow with `python -m pip install -e ".[images]"`.

### Run your first simulation

1. In the GUI, choose **File ▸ New from template ▸ Room**, or open a layout with **File ▸ Open layout…**.
2. Paste a DobotLab Python Lab script into the editor, or choose **Script ▸ Examples**.
3. Press **Run (F5)**. Use **Pause**, **Stop**, and **Reset** as needed.
4. Edit the arena with the tools on the left. The centre view is a top-down layout with a stylized 2.5D robot illustration; the robot's arm is not physically simulated.

The API source is required to run scripts that call `go` functions. You can open the GUI without it to inspect and edit layouts.

## Example script

```python
# Set the virtual odometer origin at the robot's current pose.
go.set_odometer_data(x=0, y=0, yaw=0)

# Move 50 cm, rotate 90 degrees, then read the front distance sensor.
go.set_move_dist(x=50, y=0, Vx=20, Vy=20)
go.set_rotate(r=90, Vr=40)
print(go.get_ultrasonic_data())
```

Run a script without opening the GUI:

```bash
go-sim run examples/01_square.py --api PATH_TO_MAGICIANGO_PY
go-sim run my_script.py --layout layouts/room.json --api PATH_TO_MAGICIANGO_PY
```

Scripts run as regular Python with the current user's permissions; they are not sandboxed. Run only scripts you trust. Stop is cooperative and may not interrupt a tight Python loop that makes no simulator calls.

## Project structure

```
magician-go-sim/
├── src/magician_go_sim/
│   ├── core/                physics engine, layout model, robot profile
│   ├── runtime/             DobotLab API adapter and script runner
│   ├── gui/                 simulator window and layout editor
│   └── cli.py               the `go-sim` command
├── layouts/                 example layout JSON files
├── profiles/                robot dimensions and calibration settings
├── examples/                demo scripts
├── validation/              simulator and real-robot comparisons
├── docs/                    guides and technical references
└── tests/                   automated tests
```

## Guides

| Guide | Contents |
|---|---|
| [Getting started](docs/getting-started.md) | Install, open the GUI, and run a script |
| [Writing scripts](docs/writing-scripts.md) | API names, supported calls, units, and limitations |
| [Layout editor](docs/layout-editor.md) | Tools, shortcuts, templates, and layout files |
| [Validation](docs/validation.md) | Compare simulation results with a real robot |
| [Assumptions](docs/assumptions.md) | Known, inferred, and assumed behavior |
| [Sources](docs/sources.md) | Technical references and acknowledgements |
| [Further plans](ROADMAP.md) | Possible future work |

## Development

```bash
python -m pip install -e ".[dev]"
pytest
```

GUI tests need a display. On a headless Linux machine, use `xvfb-run -a pytest`. See [CONTRIBUTING.md](CONTRIBUTING.md) for contributor guidance.

## License and names

See [LICENSE](LICENSE). Dobot and Magician Go are trademarks of Shenzhen Yuejiang Technology Co., Ltd. This project is not affiliated with Dobot. Technical sources and acknowledgements are listed in [docs/sources.md](docs/sources.md).
