import os
import shutil

from magician_go_sim.cli import main, validation_scripts
from magician_go_sim.compare import compare_dirs, parse_results
from magician_go_sim.core import Layout
from magician_go_sim.runtime.runner import run_headless
from magician_go_sim.runtime.scripts import layout_for_script

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAL = os.path.join(ROOT, "validation")


def test_every_validation_script_runs_and_prints_results():
    names = validation_scripts(VAL)
    assert len(names) >= 16
    for fn in names:
        path = os.path.join(VAL, fn)
        src = open(path, encoding="utf-8").read()
        assert "engine" not in src, "validation scripts must only use what DobotLab provides"
        lay = layout_for_script(src, path)
        assert lay is not None, fn + " needs a # layout: header"
        r = run_headless(src, lay)
        assert r.ok, (fn, r.error, r.output[-3:])
        assert parse_results("\n".join(r.output)), fn + " printed no RESULT lines"


def test_compare_flags_differences_and_suggests_scales(tmp_path):
    sim, real = tmp_path / "sim", tmp_path / "real"
    shutil.copytree(os.path.join(VAL, "results", "sim"), sim) if os.listdir(
        os.path.join(VAL, "results", "sim")) else None
    if not sim.exists():
        assert main(["validate", "--dir", VAL, "--out", str(sim)]) == 0
    real.mkdir()
    # fake a robot that drives 5 % too far and turns 5 % short
    for fn in ("V02_forward_back.txt", "V04_rotation.txt"):
        text = (sim / fn).read_text()
        out = []
        for line in text.splitlines():
            if line.startswith("RESULT odom_x_after_fwd"):
                line = "RESULT odom_x_after_fwd 52.5"
            if line.startswith("RESULT yaw_odom_after_90"):
                line = "RESULT yaw_odom_after_90 85.5"
            out.append(line)
        (real / fn).write_text("\n".join(out) + "\n")
    rows, sugg, missing = compare_dirs(str(real), str(sim), os.path.join(VAL, "tolerances.json"))
    bad = {(r[1]) for r in rows if not r[-1]}
    assert "odom_x_after_fwd" in bad and "yaw_odom_after_90" in bad
    assert sugg["linear_scale"] == 1.05 and sugg["rotation_scale"] == 0.95
    assert "V09_ultrasonic_static" in missing
