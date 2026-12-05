"""Runs a DobotLab Python Lab script against the simulator.

A script sees the same names it sees in DobotLab: `go`, `beta_go`, `m_lite`, plus `time`, `math`, `random`,
`randint`. `time.sleep/time/monotonic` follow *simulated* time. Imports of Dobot-specific module names
(see SHIM_MODULES) resolve to a shim exposing those objects, so scripts that import them still run.
"""
from __future__ import annotations

import builtins
import math
import random
import threading
import time as _time
import traceback
import types
from dataclasses import dataclass, field
from typing import Callable, List, Optional

from ..core.engine import Engine, SimCollision, SimStopped
from ..core.layout import Layout
from ..core.profile import Profile
from .helpers import BetaGo, MLite
from .loader import make_go

# Module names a script might import to reach the DobotLab objects (apiscript / betagoscript are the library
# files Dobot ships with downloaded scripts). Extend with --shim NAME on the command line if yours differ.
SHIM_MODULES = {"apiscript", "betagoscript", "dobot_api", "dobotlab", "magiciango", "magician_go", "dobot"}


class SimClock:
    """Drop-in for the `time` module inside scripts, driven by the simulation clock."""
    _EPOCH = 1_700_000_000.0

    def __init__(self, eng: Engine):
        self._e = eng

    def sleep(self, seconds):
        self._e.sleep(float(seconds))

    def time(self):
        return self._EPOCH + self._e.t

    def time_ns(self):
        return int(self.time() * 1e9)

    def monotonic(self):
        return self._e.t

    perf_counter = monotonic
    process_time = monotonic

    def __getattr__(self, name):
        return getattr(_time, name)


@dataclass
class ScriptResult:
    ok: bool
    error: Optional[str]
    output: List[str] = field(default_factory=list)
    sim_time: float = 0.0
    pose: tuple = (0.0, 0.0, 0.0)
    collided: bool = False


class ScriptRunner:
    def __init__(self, engine: Engine, api_path: Optional[str] = None, on_output: Callable[[str], None] = print,
                 extra_shims=()):
        self.engine = engine
        self.api_path = api_path
        self.on_output = on_output
        self.shims = SHIM_MODULES | set(extra_shims)
        self.thread: Optional[threading.Thread] = None
        self.running = False
        self.error: Optional[str] = None

    # ------------------------------------------------------------ public
    def start(self, source: str) -> None:
        if self.running:
            return
        self.engine.clear_stop()
        self.error = None
        self.running = True
        self.thread = threading.Thread(target=self._run, args=(source,), name="sim-script", daemon=True)
        self.thread.start()

    def join(self, timeout=None):
        if self.thread:
            self.thread.join(timeout)

    # ----------------------------------------------------------- internals
    def _namespace(self, source: str) -> dict:
        eng = self.engine
        go = make_go(eng, self.api_path)
        objects = {"go": go, "beta_go": BetaGo(eng), "m_lite": MLite(eng)}
        clock = SimClock(eng)
        shim = types.ModuleType("dobot_shim")
        shim.__dict__.update(objects)
        real_import = builtins.__import__
        shims = self.shims

        def _import(name, globals=None, locals=None, fromlist=(), level=0):
            root = name.split(".")[0]
            if level == 0 and root == "time":
                return clock
            if level == 0 and root in shims:
                return shim
            return real_import(name, globals, locals, fromlist, level)

        bi = dict(vars(builtins))
        bi["__import__"] = _import
        bi["print"] = lambda *a, sep=" ", **k: self.on_output(sep.join(str(x) for x in a))
        env = {"__name__": "__main__", "__builtins__": bi, "time": clock, "math": math, "random": random,
               "randint": random.randint}
        env.update(objects)
        return env

    def _run(self, source: str) -> None:
        eng = self.engine
        try:
            env = self._namespace(source)
            exec(compile(source, "<script>", "exec"), env)
            self.on_output("script finished")
        except SimStopped:
            self.on_output("script stopped")
        except SimCollision as e:
            self.error = str(e)
            self.on_output("script stopped: " + str(e))
        except BaseException as e:                       # includes SystemExit from a script calling exit()
            self.error = f"{type(e).__name__}: {e}"
            lines = source.splitlines()
            where = ""
            for fr in reversed(traceback.extract_tb(e.__traceback__)):
                if fr.filename == "<script>":
                    txt = lines[fr.lineno - 1].strip() if 0 < fr.lineno <= len(lines) else ""
                    where = f"  (script line {fr.lineno}: {txt})"
                    break
            self.on_output(f"script error: {self.error}{where}")
        finally:
            try:
                eng.set_continuous(0.0, 0.0, 0.0)
            finally:
                self.running = False


def run_headless(source: str, layout: Optional[Layout] = None, profile: Optional[Profile] = None,
                 api_path: Optional[str] = None, extra_shims=(), stop_on_collision: bool = False) -> ScriptResult:
    """Run a script to completion with no window and no real-time waiting (deterministic and fast)."""
    eng = Engine(layout or Layout(), profile or Profile(), realtime=False)
    eng.raise_on_collision = stop_on_collision
    out: List[str] = []
    runner = ScriptRunner(eng, api_path, out.append, extra_shims)
    runner.start(source)
    runner.join(600)
    return ScriptResult(ok=(not runner.running) and runner.error is None, error=runner.error, output=out,
                        sim_time=eng.t, pose=(eng.x, eng.y, eng.yaw), collided=eng.collided)
