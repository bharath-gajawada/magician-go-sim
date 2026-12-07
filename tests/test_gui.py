"""GUI tests: need a display (use `xvfb-run -a pytest` on a headless machine); skipped otherwise."""
import gc
import json
import math
import os
import tkinter as tk

import pytest

try:
    _root = tk.Tk()
    _root.destroy()
    HAVE_DISPLAY = True
except tk.TclError:
    HAVE_DISPLAY = False

pytestmark = pytest.mark.skipif(not HAVE_DISPLAY, reason="no display available")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def app():
    from magician_go_sim.gui.app import App
    root = tk.Tk()
    a = App(root, os.path.join(ROOT, "layouts", "blank.json"))
    root.update()
    a.canvas.fit_view()
    root.update()
    a.snap_var.set("1")
    yield a
    a.dirty = False
    a.shutdown()
    root.destroy()
    del a
    gc.collect()          # free Tk variables on the main thread (otherwise a worker thread blocks on them)


class Ev:
    def __init__(self, app, wx, wy, state=0):
        self.x, self.y = app.canvas.w2s(wx, wy)
        self.state, self.delta = state, 0


def press(app, wx, wy, state=0):
    app.canvas.on_press(Ev(app, wx, wy, state))


def drag(app, a, b, state=0):
    press(app, *a, state)
    app.canvas.on_drag(Ev(app, *b, state))
    app.canvas.on_release(Ev(app, *b, state))


def test_draw_resize_rotate_wall_and_undo_redo(app):
    app.tool.set("wall")
    drag(app, (100, 100), (140, 110))
    assert len(app.layout.walls) == 1 and app.sel == ("wall", 0)
    w = app.layout.walls[0]
    assert (w.cx, w.cy, w.w, w.h) == (120, 105, 40, 10)

    app.tool.set("select")
    # resize: drag the top-right corner (index 0) outwards by (+10, +20)
    cx, cy = app.layout.walls[0].corners()[0]
    drag(app, (cx, cy), (cx + 10, cy + 20))
    w = app.layout.walls[0]
    assert (w.w, w.h) == (50, 30) and w.cx == 125

    # rotate with the knob: drag it to the right of the centre -> angle -90
    kx, ky = app.canvas.wall_handles(w)[4][2]
    drag(app, (kx, ky), (w.cx + 60, w.cy))
    assert app.layout.walls[0].angle == -90

    # undo three times returns to an empty floor, redo brings the wall back
    for _ in range(3):
        app.undo()
    assert app.layout.walls == []
    for _ in range(3):
        app.redo()
    assert app.layout.walls[0].angle == -90


def test_move_item_with_snap_and_properties_panel(app):
    app.snap_var.set("5")
    app.tool.set("waypoint")
    press(app, 52, 48)
    wp = app.layout.waypoints[0]
    assert (wp.x, wp.y) == (50, 50)
    app.tool.set("select")
    drag(app, (50, 50), (83, 71))
    assert (wp.x, wp.y) == (85, 70)
    app.props._vars["x"][0].set("120")
    app.props.commit()
    assert wp.x == 120
    app.undo()
    assert app.layout.waypoints[0].x == 85


def test_start_pose_aim_and_engine_follows(app):
    app.tool.set("start")
    press(app, 60, 60)
    app.canvas.on_drag(Ev(app, 60, 100))
    app.canvas.on_release(Ev(app, 60, 100))
    assert app.layout.start == (60, 60, 90.0)
    assert (app.engine.x, app.engine.y, app.engine.yaw) == (60, 60, 90.0)


def test_templates_duplicate_delete_and_keyboard(app):
    app.new_from_template("maze")
    assert len(app.layout.walls) > 10
    app.new_from_template("blank")
    app.tool.set("object")
    press(app, 100, 100)
    app.tool.set("select")
    app.duplicate()
    assert len(app.layout.objects) == 2
    app.delete_selected()
    assert len(app.layout.objects) == 1

    class K:
        widget = app.canvas
        keysym = "w"
        state = 0
    app._on_key(K)
    assert app.tool.get() == "wall"


def test_save_and_open_roundtrip_and_background(app, tmp_path):
    from magician_go_sim.core.layout import Background, Layout
    app.tool.set("sign")
    press(app, 150, 80)
    p = tmp_path / "lay.json"
    app.layout.save(str(p))
    assert Layout.load(str(p)).signs[0].name == "stop"
    pil = pytest.importorskip("PIL.Image")
    img = tmp_path / "plan.png"
    pil.new("RGB", (40, 20), "white").save(img)
    app.layout.background = Background(path=str(img), x=0, y=0, width=100, opacity=0.5)
    app.root.update()
    app.canvas.draw()          # must not raise
    app.layout.save(str(p))
    assert json.loads(p.read_text())["background"]["width"] == 100
    assert Layout.load(str(p)).background.path == str(img)


def test_robot_render_has_2_5d_details_and_accurate_footprint(app):
    from magician_go_sim.core.geometry import robot_polygon

    app.canvas.draw()
    for tag in ("robot-body", "robot-arm", "robot-wheel"):
        assert app.canvas.find_withtag(tag)

    footprint = app.canvas.find_withtag("robot-footprint")
    assert len(footprint) == 1
    expected = [coord for point in robot_polygon(
        app.engine.x, app.engine.y, app.engine.yaw,
        app.engine.profile.length_cm, app.engine.profile.width_cm,
    ) for coord in app.canvas.w2s(*point)]
    assert app.canvas.coords(footprint[0]) == pytest.approx(expected)


def test_script_run_from_gui_and_collision_flag(app):
    app.editor.delete("1.0", tk.END)
    app.editor.insert("1.0", "go.set_move_dist(x=30, y=0, Vx=50, Vy=50)\nprint(go.get_odometer_data())\n")
    app.speed_var.set("25x")
    app.run_script()
    import time
    t0 = time.time()
    while app.runner.running and time.time() - t0 < 20:
        app.root.update()
        time.sleep(0.02)
    app.root.update()
    app._update_log()
    assert app.runner.error is None
    assert "30.0" in app.log.get("1.0", tk.END)
