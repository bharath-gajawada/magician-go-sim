"""Compare real-robot output with simulator output for the validation scripts.

Both sides are plain text files containing `RESULT <name> <value>` lines (copy the DobotLab console output).
"""
from __future__ import annotations

import json
import os
import re
from typing import Dict, List, Optional, Tuple

_LINE = re.compile(r"^\s*RESULT\s+(\S+)\s+(\S+)\s*$")


def parse_results(text: str) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for line in text.splitlines():
        m = _LINE.match(line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def parse_profile_line(text: str) -> Dict[str, float]:
    """Sim result files start with `# PROFILE linear_scale=1.0 rotation_scale=1.0`."""
    m = re.search(r"^#\s*PROFILE\s+(.*)$", text, re.M)
    vals: Dict[str, float] = {}
    if m:
        for kv in m.group(1).split():
            k, _, v = kv.partition("=")
            try:
                vals[k] = float(v)
            except ValueError:
                pass
    return vals


def tolerance_for(name: str, rules: Dict[str, float]) -> float:
    best, tol = "", rules.get("default", 2.0)
    for prefix, v in rules.items():
        if prefix.startswith("_") or prefix == "default":
            continue
        if name.startswith(prefix) and len(prefix) > len(best):
            best, tol = prefix, v
    return tol


def _num(s: str) -> Optional[float]:
    try:
        return float(s)
    except ValueError:
        return None


def compare_dirs(real_dir: str, sim_dir: str, tol_path: Optional[str] = None):
    """Return (rows, suggestions, missing). rows = (script, name, real, sim, delta, tol, ok)."""
    rules = {}
    if tol_path and os.path.exists(tol_path):
        rules = json.load(open(tol_path, encoding="utf-8"))
    rows: List[tuple] = []
    missing: List[str] = []
    all_real: Dict[str, str] = {}
    all_sim: Dict[str, str] = {}
    sim_profile: Dict[str, float] = {}
    for fn in sorted(os.listdir(sim_dir)):
        if not fn.endswith(".txt"):
            continue
        script = fn[:-4]
        sim_text = open(os.path.join(sim_dir, fn), encoding="utf-8").read()
        sim = parse_results(sim_text)
        sim_profile.update(parse_profile_line(sim_text))
        rp = os.path.join(real_dir, fn)
        if not os.path.exists(rp):
            missing.append(script)
            continue
        real = parse_results(open(rp, encoding="utf-8").read())
        all_real.update(real)
        all_sim.update(sim)
        for name in sorted(set(sim) | set(real)):
            r, s = real.get(name), sim.get(name)
            if r is None or s is None:
                rows.append((script, name, r, s, None, None, False))
                continue
            rn, sn = _num(r), _num(s)
            if rn is None or sn is None:
                rows.append((script, name, r, s, None, None, r == s))
                continue
            tol = tolerance_for(name, rules)
            rows.append((script, name, rn, sn, rn - sn, tol, abs(rn - sn) <= tol))
    return rows, _suggest(all_real, all_sim, sim_profile), missing


def _ratio(real: Dict[str, str], sim: Dict[str, str], name: str) -> Optional[float]:
    r, s = _num(real.get(name, "")), _num(sim.get(name, ""))
    if r is None or s is None or abs(s) < 1e-6:
        return None
    return r / s


def _suggest(real, sim, sim_profile) -> Dict[str, float]:
    """Suggested profile values from the straight-line and rotation tests."""
    out: Dict[str, float] = {}
    k = _ratio(real, sim, "odom_x_after_fwd")
    if k and 0.5 < k < 1.5:
        out["linear_scale"] = round(sim_profile.get("linear_scale", 1.0) * k, 4)
    k = _ratio(real, sim, "yaw_odom_after_90")
    if k and 0.5 < k < 1.5:
        out["rotation_scale"] = round(sim_profile.get("rotation_scale", 1.0) * k, 4)
    t_real, t_sim = _num(real.get("time_per_odometer_read_s", "")), _num(sim.get("time_per_odometer_read_s", ""))
    if t_real is not None and t_sim is not None:
        out["rpc_latency_s"] = round(max(0.0, t_real), 3)
    return out


def format_report(rows, suggestions, missing) -> str:
    lines = [f"{'script':26s} {'result':32s} {'real':>10s} {'sim':>10s} {'delta':>8s} {'tol':>6s}  status"]
    lines.append("-" * 104)
    passed = failed = 0
    for script, name, r, s, d, tol, ok in rows:
        passed += ok
        failed += not ok
        fmt = lambda v: "-" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))
        lines.append(f"{script:26s} {name:32s} {fmt(r):>10s} {fmt(s):>10s} {fmt(d):>8s} {fmt(tol):>6s}  "
                     f"{'ok' if ok else 'DIFF'}")
    lines.append("-" * 104)
    lines.append(f"{passed} within tolerance, {failed} different")
    if missing:
        lines.append("no real-robot file for: " + ", ".join(missing))
    if suggestions:
        lines.append("")
        lines.append("Suggested profile values (paste into your profile JSON, then re-run `go-sim validate --api PATH`):")
        lines.append(json.dumps(suggestions, indent=2))
    return "\n".join(lines)
