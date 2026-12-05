import pytest

from magician_go_sim import templates
from magician_go_sim.core import Layout, Marker, Profile
from magician_go_sim.runtime.runner import run_headless


def run(src, layout=None, **kw):
    return run_headless(src, layout or Layout(width=400, height=300, start=(60, 150, 0)), **kw)


def test_script_clock_is_simulated_time():
    r = run("t0 = time.time()\ntime.sleep(2.5)\nprint(round(time.time() - t0, 2))\nimport time as t\n"
            "from time import sleep\nsleep(1)\nprint(round(t.monotonic(), 1))")
    assert r.ok and r.output[0] == "2.5" and r.output[1] == "3.5"


def test_dobot_module_imports_resolve_to_shims():
    r = run("from apiscript import *\nimport betagoscript\nfrom dobotlab import go as g2\nprint(g2 is go)\n"
            "print(betagoscript.beta_go is beta_go)")
    assert r.ok and r.output[:2] == ["True", "True"]


def test_extra_shim_name():
    assert not run("import my_custom_dobot_lib").ok
    assert run("import my_custom_dobot_lib\nprint(my_custom_dobot_lib.go is go)",
               extra_shims=["my_custom_dobot_lib"]).ok


def test_missing_api_file_has_actionable_error(tmp_path):
    from magician_go_sim.runtime.loader import load_api_module

    missing = tmp_path / "missing_MagicianGo.py"
    with pytest.raises(FileNotFoundError, match="--api PATH"):
        load_api_module(str(missing))


def test_official_stop_sign_demo_runs_unchanged():
    """Code from the Magician Go User Guide (5.3.1.3), wrapped in a loop that ends after a stop sign is seen."""
    lay = templates.line_track_oval()
    lay.signs = [Marker(250, 100, name="stop", angle=90)]
    src = '''
go.set_trace_speed(speed=20)
beta_go.set_ptp_car()
go.set_auto_trace(trace=1)
seen = 0
while seen < 3:
    if beta_go.car_camera_is_detected(sign_name="stop"):
        go.set_trace_speed(speed=0)
        go.set_auto_trace(trace=0)
        seen += 1
        time.sleep(0.5)
    else:
        go.set_trace_speed(speed=20)
        go.set_auto_trace(trace=1)
print("stopped at a sign", seen)
'''
    r = run(src, lay)
    assert r.ok, r.error
    assert r.output[0] == "stopped at a sign 3"


def test_official_arm_camera_demo_calls():
    src = '''
beta_go.set_arm_camera_model(index=1)
beta_go.set_ptp_car()
time.sleep(1)
datalist = go.get_arm_camera_obj()
if datalist["count"]:
    grab_ind = randint(0, int(datalist["count"] - 1))
    grab_obj = datalist["dl_obj"][grab_ind]
    x_c = grab_obj["x"] + grab_obj["w"] / 2
    y_c = grab_obj["y"] + grab_obj["h"] / 2
    p_x, p_y = beta_go.imgxy_to_armxy(x_c, y_c, 0)
    m_lite.set_ptpcmd(1, p_x, p_y, 10, -80.0887)
    m_lite.set_ptpcmd(1, p_x, p_y, -8, -80.0887)
    m_lite.set_endeffector_suctioncup(enable=True, on=True)
    print("picked block id", grab_obj["id"])
'''
    lay = Layout(width=300, height=200, start=(50, 100, 0), objects=[Marker(75, 100, "green")])
    r = run(src, lay)
    assert r.ok, r.error
    assert r.output[0] == "picked block id 3"


def test_stop_point_stops_near_point():
    r = run("go.set_odometer_data(x=0, y=0, yaw=0)\nbeta_go.stop_point(point=[60, 0], scope=20, err=2)\n"
            "o = go.get_odometer_data()\nprint(round(o['x']), round(o['y']))")
    assert r.ok and r.output[0] == "60 0"


def test_unsimulated_helper_calls_warn_instead_of_crashing():
    r = run("beta_go.some_new_function(1, 2)\nm_lite.set_something()\nprint('still running')")
    assert r.ok and r.output[0] == "still running"


def test_unknown_go_method_is_a_script_error_with_line_number():
    r = run("x = 1\ngo.fly_away()\n")
    assert not r.ok and "script line 2" in r.output[-1] and "fly_away" in r.output[-1]


def test_stop_request_ends_script():
    from magician_go_sim.core import Engine
    from magician_go_sim.runtime.runner import ScriptRunner
    eng = Engine(Layout(), Profile(), realtime=True)
    eng.speed = 10
    out = []
    runner = ScriptRunner(eng, None, out.append)
    runner.start("while True:\n    go.get_odometer_data()\n    time.sleep(0.1)\n")
    import time as real
    real.sleep(0.3)
    eng.request_stop()
    runner.join(5)
    eng.close()
    assert not runner.running and out[-1] == "script stopped"
