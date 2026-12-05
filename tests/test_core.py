import math

import pytest

from magician_go_sim import templates
from magician_go_sim.core import Engine, Layout, Marker, Profile, Wall
from magician_go_sim.core.geometry import oriented_rect, polygons_intersect, ray_polygon, wrap180
from magician_go_sim.runtime.runner import run_headless


def run(src, layout=None, profile=None, **kw):
    r = run_headless(src, layout or Layout(width=400, height=300, start=(60, 150, 0)), profile, **kw)
    assert r.ok, r.error or r.output
    return r


# ---------------------------------------------------------------- geometry
def test_wrap180():
    assert wrap180(270) == -90 and wrap180(-180) == 180 and wrap180(180) == 180


def test_sat_and_rays_with_rotated_wall():
    wall = oriented_rect(100, 100, 50, 10, 45)
    far = oriented_rect(300, 300, 10, 10, 0)
    near = oriented_rect(100, 100, 5, 5, 0)
    assert polygons_intersect(wall, near) and not polygons_intersect(wall, far)
    d = ray_polygon(0, 100, 1, 0, wall)
    assert d is not None and 60 < d < 100
    assert ray_polygon(0, 0, -1, 0, wall) is None


# ----------------------------------------------------------------- layout
def test_layout_roundtrip_and_templates(tmp_path):
    for name in templates.names():
        lay = templates.build(name)
        p = tmp_path / f"{name}.json"
        lay.save(str(p))
        assert Layout.load(str(p)).to_dict() == lay.to_dict()


def test_v1_millimetre_layout_is_migrated():
    old = {"version": 1, "floor": {"width": 3000, "height": 2000}, "start": {"x": 300, "y": 300, "yaw": 0},
           "walls": [{"x0": 1000, "y0": 500, "x1": 1100, "y1": 1500}], "line": [[100, 100], [500, 100]],
           "objects": [{"x": 900, "y": 350, "color": "red", "shape": "cube", "tag_id": 0}]}
    lay = Layout.from_dict(old)
    assert (lay.width, lay.height) == (300, 200)
    w = lay.walls[0]
    assert (round(w.cx), round(w.cy), round(w.w), round(w.h)) == (105, 100, 10, 100)
    assert lay.objects[0].x == 90


# ----------------------------------------------------------------- motion
def test_units_are_cm_and_odometer_is_start_relative():
    r = run("go.set_move_dist(x=50, y=0, Vx=20, Vy=20)\nprint(go.get_odometer_data())")
    assert "'x': 50.0" in r.output[0]
    assert 2.4 < r.sim_time < 2.7          # 50 cm at 20 cm/s + API latency


def test_rotation_is_counter_clockwise_positive():
    r = run("go.set_rotate(r=90, Vr=40)")
    assert r.pose[2] == pytest.approx(90, abs=0.5)
    r = run("go.set_rotate(r=-90, Vr=40)")
    assert r.pose[2] == pytest.approx(-90, abs=0.5)


def test_move_pos_wrapper_rotates_back_first():
    r = run("go.set_rotate(r=40, Vr=60)\ngo.set_move_pos(x=40, y=30, s=20)")
    assert r.pose[0] == pytest.approx(100, abs=0.5) and r.pose[1] == pytest.approx(180, abs=0.5)
    assert r.pose[2] == pytest.approx(0, abs=0.5)


def test_arcs():
    r = run("go.set_rotate(r=90, Vr=60)\ngo.set_arc_rad(velocity=20, radius=30, angle=90, mode=1)")
    assert r.pose[:2] == pytest.approx((90, 180), abs=0.6) and r.pose[2] == pytest.approx(0, abs=0.5)


def test_odometer_reset_leaves_imu_alone():
    r = run("go.set_rotate(r=30, Vr=60)\ngo.set_odometer_data(x=0, y=0, yaw=0)\n"
            "print(go.get_odometer_data()['yaw'], round(go.get_imu_angle()['yaw']))")
    assert r.output[0] == "0.0 30"


def test_collision_stops_at_wall_and_can_raise():
    lay = Layout(width=400, height=300, start=(60, 150, 0), walls=[Wall(200, 150, 10, 300)])
    r = run_headless("res = go.set_move_dist(x=300, y=0, Vx=50, Vy=50)\nprint(res['collision'])", lay)
    assert r.ok and r.output[0] == "True" and r.collided
    assert r.pose[0] == pytest.approx(195 - 23.15, abs=0.5)
    r = run_headless("go.set_move_dist(x=300, y=0, Vx=50, Vy=50)", lay, stop_on_collision=True)
    assert not r.ok and "collision" in r.error


# ---------------------------------------------------------------- sensors
def test_ultrasonic_has_30cm_range_and_60deg_sector():
    lay = Layout(width=400, height=300, start=(100, 150, 0),
                 walls=[Wall(100 + 23.15 + 20 + 1, 150, 2, 300)])
    r = run("print(go.get_ultrasonic_data())", lay)
    d = eval(r.output[0])
    assert d["front"] == pytest.approx(20, abs=0.1)
    assert d["left"] == 30.0 and d["right"] == 30.0          # nothing in range -> reports the range limit
    # an obstacle 25 cm away but 20 degrees off-axis is still inside the 60 degree sector
    lay2 = Layout(width=400, height=300, start=(100, 150, 0), walls=[Wall(100 + 23.15 + 24, 150 + 9, 2, 6)])
    assert eval(run("print(go.get_ultrasonic_data())", lay2).output[0])["front"] < 30


def test_safety_switch_blocks_motion_toward_obstacle():
    lay = Layout(width=400, height=300, start=(60, 150, 0), walls=[Wall(150, 150, 4, 100)])
    p = Profile(safety_switch=True)
    r = run_headless("res = go.set_move_dist(x=100, y=0, Vx=20, Vy=20)\nprint(res['aborted'])", lay, p)
    assert r.output[0] == "obstacle" and not r.collided
    assert 150 - 2 - 23.15 - 30 - 0.5 < r.pose[0] < 150 - 2 - 23.15 - 29


def test_battery_drains_and_cuts_off():
    r = run("b0 = go.get_power_voltage()\ngo.set_move_dist(x=200, y=0, Vx=50, Vy=50)\n"
            "b1 = go.get_power_voltage()\nprint(b0['powerPercentage'] > b1['powerPercentage'])")
    assert r.output[0] == "True"
    eng = Engine(Layout(), Profile(), realtime=False)
    eng.battery_pct = 4.0
    from magician_go_sim.core.engine import _Rel
    eng.enqueue(_Rel(50, 0, 20, 20, eng.profile), True)
    assert eng.alarm == "low_battery" and eng.x == pytest.approx(eng.layout.start[0])


def test_cameras_use_dobotlab_dict_format():
    lay = Layout(width=300, height=200, start=(50, 100, 0), objects=[Marker(72, 105, "red"), Marker(80, 95, "blue")],
                 signs=[Marker(103, 100, name="stop")])
    r = run("d = go.get_arm_camera_obj()\nprint(d['count'], sorted(o['id'] for o in d['dl_obj']))\n"
            "print(sorted(d['dl_obj'][0]))\nprint(beta_go.car_camera_is_detected(sign_name='stop'), "
            "beta_go.car_camera_is_detected('wh'))", lay)
    assert r.output[0] == "2 [0, 2]"
    assert r.output[1] == "['h', 'id', 'w', 'x', 'y']"
    assert r.output[2] == "True False"


def test_car_camera_range_profile_limits_sign_detection():
    lay = Layout(width=300, height=200, start=(60, 100, 0),
                 signs=[Marker(60 + 23.15 + 25, 100, name="stop")])
    p = Profile(car_cam_range_cm=20, sign_range_cm=50)
    assert run("print(beta_go.car_camera_is_detected('stop'))", lay, p).output[0] == "False"
    p.car_cam_range_cm = 30
    assert run("print(beta_go.car_camera_is_detected('stop'))", lay, p).output[0] == "True"


def test_line_trace_follows_official_pid_values():
    lay = templates.line_track_oval()
    r = run("go.set_trace_pid(p=0.5, i=0, d=0.5)\ngo.set_trace_speed(speed=20)\ngo.set_auto_trace(trace=1)\n"
            "time.sleep(30)\ngo.set_auto_trace(trace=0)", lay)
    assert 500 < r.sim_time * 20 and r.collided is False
