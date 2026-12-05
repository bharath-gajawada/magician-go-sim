"""Command line: `go-sim gui | run | validate | compare | templates`."""
from __future__ import annotations

import argparse
import os
import sys

from . import __version__, templates
from .compare import compare_dirs, format_report
from .core.layout import Layout
from .core.profile import Profile
from .runtime.runner import run_headless
from .runtime.scripts import find_file, layout_for_script


def _load_profile(path):
    return Profile.load(path) if path else Profile()


def cmd_gui(a) -> int:
    from .gui.app import launch
    launch(layout_path=a.layout, script_path=a.script, profile_path=a.profile, api_path=a.api)
    return 0


def cmd_run(a) -> int:
    source = open(a.script, encoding="utf-8").read()
    layout = Layout.load(a.layout) if a.layout else layout_for_script(source, a.script) or Layout()
    res = run_headless(source, layout, _load_profile(a.profile), a.api, extra_shims=a.shim or (),
                       stop_on_collision=a.stop_on_collision)
    print("\n".join(res.output))
    x, y, yaw = res.pose
    print(f"\n[sim] {'ok' if res.ok else 'FAILED'}  sim time {res.sim_time:.1f} s  "
          f"pose ({x:.1f}, {y:.1f}, {yaw:.0f} deg)  collided={res.collided}")
    return 0 if res.ok else 1


def validation_scripts(directory, only=()):
    files = sorted(f for f in os.listdir(directory) if f.startswith("V") and f.endswith(".py"))
    if only:
        files = [f for f in files if any(f.startswith(o) for o in only)]
    return files


def cmd_validate(a) -> int:
    d = a.dir
    out_dir = a.out or os.path.join(d, "results", "sim")
    os.makedirs(out_dir, exist_ok=True)
    profile = _load_profile(a.profile)
    bad = 0
    for fn in validation_scripts(d, a.only):
        path = os.path.join(d, fn)
        source = open(path, encoding="utf-8").read()
        layout = layout_for_script(source, path) or Layout()
        res = run_headless(source, layout, profile, a.api)
        header = (f"# PROFILE linear_scale={profile.linear_scale} rotation_scale={profile.rotation_scale} "
                  f"rpc_latency_s={profile.rpc_latency_s}\n")
        with open(os.path.join(out_dir, fn[:-3] + ".txt"), "w", encoding="utf-8") as f:
            f.write(header + "\n".join(res.output) + "\n")
        bad += not res.ok
        print(f"{'ok  ' if res.ok else 'FAIL'}  {fn:34s} sim {res.sim_time:7.1f} s"
              + ("" if res.ok else f"   {res.error}"))
    print(f"\nsim results written to {out_dir}")
    return 1 if bad else 0


def cmd_compare(a) -> int:
    real = a.real or os.path.join(a.dir, "results", "real")
    sim = a.sim or os.path.join(a.dir, "results", "sim")
    tol = a.tolerances or os.path.join(a.dir, "tolerances.json")
    if not os.path.isdir(real) or not any(f.endswith(".txt") for f in os.listdir(real)):
        print(f"No real-robot results in {real}.\nRun the V*.py scripts in DobotLab and save each console output as "
              f"{real}/<script name>.txt (e.g. V02_forward_back.txt).")
        return 2
    rows, sugg, missing = compare_dirs(real, sim, tol)
    print(format_report(rows, sugg, missing))
    return 0 if all(r[-1] for r in rows) else 1


def cmd_templates(a) -> int:
    for n in templates.names():
        print(f"{n:16s} {templates.TEMPLATES[n][0]}")
    if a.export:
        os.makedirs(a.export, exist_ok=True)
        for n in templates.names():
            templates.build(n).save(os.path.join(a.export, n + ".json"))
        print(f"\nexported to {a.export}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="go-sim", description="Dobot Magician Go simulator")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd")

    g = sub.add_parser("gui", help="open the simulator window")
    g.add_argument("--layout"); g.add_argument("--script"); g.add_argument("--profile"); g.add_argument("--api")
    g.set_defaults(fn=cmd_gui)

    r = sub.add_parser("run", help="run a DobotLab script headless and print its output")
    r.add_argument("script"); r.add_argument("--layout"); r.add_argument("--profile"); r.add_argument("--api")
    r.add_argument("--shim", action="append", help="extra module name that resolves to go/beta_go/m_lite")
    r.add_argument("--stop-on-collision", action="store_true")
    r.set_defaults(fn=cmd_run)

    v = sub.add_parser("validate", help="run the validation scripts in the simulator")
    v.add_argument("only", nargs="*", help="script prefixes, e.g. V02 V04")
    v.add_argument("--dir", default="validation"); v.add_argument("--out"); v.add_argument("--profile")
    v.add_argument("--api")
    v.set_defaults(fn=cmd_validate)

    c = sub.add_parser("compare", help="compare real-robot results with simulator results")
    c.add_argument("--dir", default="validation"); c.add_argument("--real"); c.add_argument("--sim")
    c.add_argument("--tolerances")
    c.set_defaults(fn=cmd_compare)

    t = sub.add_parser("templates", help="list layout templates (optionally export them as JSON)")
    t.add_argument("--export", metavar="DIR")
    t.set_defaults(fn=cmd_templates)

    a = p.parse_args(argv)
    if not getattr(a, "fn", None):
        p.print_help()
        return 0
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
