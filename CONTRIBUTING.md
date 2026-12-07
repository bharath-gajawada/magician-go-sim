# Contributing

Bug reports, documentation improvements, and pull requests are welcome.

## About this project

Magician Go Simulator runs supported DobotLab Python Lab scripts against a virtual Magician Go arena. The core models
the chassis and selected sensors; arm movement and some Dobot helper functions are approximations. The GUI is a
top-down layout editor with a stylized 2.5D robot illustration.

The local DobotLab `MagicianGo.py` file is not included in the repository. Scripts that use the `go` API need a local
copy passed with `--api`; it is used to load the expected `MagicianGoApi` interface, not to connect to a physical
robot. See [Getting started](docs/getting-started.md) and [Writing scripts](docs/writing-scripts.md).

## Project map

| Path | Contents |
|---|---|
| `src/magician_go_sim/core/` | Arena, robot profile, geometry, and simulation engine |
| `src/magician_go_sim/runtime/` | DobotLab API loading, helpers, and script runner |
| `src/magician_go_sim/gui/` | Tkinter simulator window and layout editor |
| `layouts/`, `profiles/` | Example arenas and robot calibration settings |
| `examples/` | DobotLab-style demo scripts |
| `validation/` | Scripts and workflow for comparing simulator and real-robot results |
| `tests/` | Automated test suite |
| `docs/` | User guides, assumptions, calibration, and sources |

## Set up and run

Use Python 3.9 or newer. From the repository root, install the development dependencies:

```bash
python -m pip install -e ".[dev]"
```

Open the GUI with a local API file:

```bash
go-sim gui --api PATH_TO_MAGICIANGO_PY
```

You can open the GUI without `--api` to edit layouts, but API-dependent scripts will not run. To run a sample script
without the GUI:

```bash
go-sim run examples/01_square.py --api PATH_TO_MAGICIANGO_PY
```

## Tests

Run the full automated suite from the repository root:

```bash
python -m pytest
```

GUI tests need a display. On a headless Linux machine, run `xvfb-run -a python -m pytest`. Tests that require
DobotLab's local API source are skipped when it is absent.

## Contribution guidelines

- Keep internal distances in centimetres, time in seconds, and angles in degrees.
- Put uncertain robot behavior in `src/magician_go_sim/core/profile.py` with an `[assumed]` note; avoid embedding
  calibration guesses in the engine.
- Add focused tests for behavior changed or fixed. Run the full suite before submitting.
- Keep validation scripts compatible with DobotLab: use its `go`, `beta_go`, `m_lite`, and `time` names, and print
  comparison values as `RESULT <name> <value>`.
- Read each validation script's setup and safety notes before running it on hardware. Real-robot output files under
  `validation/results/real/` are ignored by default; only publish results that have been reviewed and intentionally
  added.
- Do not commit local API source, credentials, private keys, or robot result files unless they are explicitly intended
  for publication.

## Pull requests and measurements

Explain the user-visible change or bug fix and include the tests you ran. If sharing real-robot measurements, remove
personal or sensitive information and include the robot firmware version when known.
