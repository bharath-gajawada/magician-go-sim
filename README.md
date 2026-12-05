# Magician Go Simulator

Simulate scripts written for DobotLab Python Lab for the Magician Go in a virtual arena, without a robot. The simulator models chassis motion and selected sensors; arm movement and some helper APIs are approximations. Running scripts requires a local `MagicianGo.py` API file supplied with `--api`.

![status: beta](https://img.shields.io/badge/status-beta-orange) ![python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![license MIT](https://img.shields.io/badge/license-MIT-green)

## Quick start

Requires Python 3.9+ and Tk. On Debian/Ubuntu, install Tk with `sudo apt install python3-tk`.

From a repository checkout:

```bash
cd magician-go-sim
pip install -e .                 # add ".[images]" for background-image support
go-sim gui --api PATH_TO_MAGICIANGO_PY
```

1. Choose **File ▸ New from template ▸ Room**, or create a layout.
2. Paste a script into the editor or choose **Script ▸ Examples**.
3. Press **Run (F5)**. Pause or stop the simulation as needed.

To run without the GUI:

```bash
go-sim run examples/01_square.py --api PATH_TO_MAGICIANGO_PY
go-sim run my_script.py --layout layouts/room.json --api PATH_TO_MAGICIANGO_PY
```

Scripts execute as regular Python with the permissions of the current user; they are not sandboxed. Run only scripts you trust. Stop is cooperative and may not interrupt a tight Python loop that makes no simulator calls.

## Example

```python
go.set_odometer_data(x=0, y=0, yaw=0)
go.set_move_dist(x=50, y=0, Vx=20, Vy=20)
go.set_rotate(r=90, Vr=40)
print(go.get_ultrasonic_data())
```

## Repository layout

```
magician-go-sim/
├── src/magician_go_sim/     simulator package
│   ├── core/                physics engine, layout model, robot profile
│   ├── runtime/             DobotLab API layer and script runner
│   ├── gui/                 Tk window, layout editor, undo/redo
│   ├── templates.py         ready-made layouts
│   └── cli.py               the `go-sim` command
├── layouts/                 layout JSON files
├── profiles/                robot profiles
├── examples/                demo scripts
├── validation/              real-robot and simulator validation scripts
├── docs/                    documentation
└── tests/                   automated tests
```

## Documentation

| Guide | Contents |
|---|---|
| [Getting started](docs/getting-started.md) | Installation, first run, command line |
| [Writing scripts](docs/writing-scripts.md) | Supported calls, units, imports, limitations |
| [Layout editor](docs/layout-editor.md) | Tools, shortcuts, templates, file format |
| [Validation](docs/validation.md) | Compare simulator results with a real robot |
| [Assumptions](docs/assumptions.md) | Known, inferred, and assumed behavior |
| [Sources](docs/sources.md) | Technical references and acknowledgements |
| [Further plans](ROADMAP.md) | Ideas for future development |

## Development

```bash
pip install -e ".[dev]"
pytest                          # GUI tests need a display; on a server: xvfb-run -a pytest
```

Contributions welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

## License and names

See [LICENSE](LICENSE). Dobot and Magician Go are trademarks of Shenzhen Yuejiang Technology Co., Ltd. This project is not affiliated with Dobot. Technical sources and acknowledgements are listed in [docs/sources.md](docs/sources.md).
