# Getting started

## Requirements

- Python 3.9 or newer.
- Tk, which is included with most Python installations. On Debian or Ubuntu, install it with `sudo apt install python3-tk`.
- A local DobotLab `MagicianGo.py` file to run scripts that call the robot API. The file is not included in this project.

An **API** is the set of functions a program uses to request actions or read data. Here, `MagicianGo.py` supplies Dobot's `MagicianGoApi` class and functions such as `set_move_dist`. The simulator uses those function definitions to support DobotLab scripts in the virtual arena. It does not use this file to connect to a real robot.

## Install and open the GUI

From the repository folder:

```bash
python -m pip install -e .
go-sim gui --api PATH_TO_MAGICIANGO_PY
```

Replace `PATH_TO_MAGICIANGO_PY` with the path to your local API file. You can open the GUI without `--api` to edit layouts, but API-dependent scripts will not run.

Optional: install Pillow to use a background floor-plan image:

```bash
python -m pip install -e ".[images]"
```

## Use the GUI

1. **Choose a floor plan.** Select **File ▸ New from template** or **File ▸ Open layout…**.
2. **Add the scene.** Use the left-side tools to draw walls, place the start pose, and add waypoints, line tracks, camera objects, tags, or signs.
3. **Load or write a script.** Paste code into the right-side editor, or select **Script ▸ Examples**.
4. **Run it.** Press **Run (F5)**. Pause, stop, or reset the robot with the buttons above the editor.
5. **Inspect the result.** The console shows script output and API calls. The centre arena shows the top-down layout and a stylized 2.5D robot; arm movement is illustrative, not physically simulated.

The centre arena zooms with the mouse wheel; right- or middle-drag to pan, and press **F** to fit the floor to the view. See [Layout editor](layout-editor.md) for tools and shortcuts.

## Command line

```bash
go-sim gui [--layout FILE] [--script FILE] [--profile FILE] [--api FILE]
go-sim run SCRIPT [--layout FILE] [--profile FILE] [--api FILE] [--stop-on-collision]
go-sim validate [V02 V04 ...] [--api FILE]
go-sim compare
go-sim templates [--export DIR]
```

`go-sim run` runs deterministically without real-time delay. A five-minute simulated script can finish in a moment.

## Safety and limitations

Scripts execute as regular Python with the current user's permissions; the runner is not a security sandbox. Run only scripts you trust. Stop is cooperative and may not interrupt a tight Python loop that makes no simulator calls.

The simulator models the Magician Go chassis and selected sensors. Some helper functions are approximations, and arm motion is not physically modelled. Read [Writing scripts](writing-scripts.md) and [Assumptions](assumptions.md) before relying on simulated behavior.
